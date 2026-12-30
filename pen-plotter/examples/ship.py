"""A notebook page on how a cargo ship works: why it floats, stays upright and moves.

The ship is a made-up but typical container ship, in metres: 200 long, 32 wide, 11 deep in the water.
x runs from the stern to the bow, y to port and z up from the keel.

    python examples/ship.py
    penplot svg examples/ship.svg --scale 1 -c neptune4pro.toml -o ship.gcode
"""

from __future__ import annotations

import cmath
import math
import random
from pathlib import Path

import numpy as np

from notebook import label, note, save, spot
from sketch import Drawing, Model, View, vec

LENGTH, BEAM, DEPTH, DRAUGHT = 200.0, 32.0, 18.0, 11.0
SEA_WATER = 1.025  # tonnes in a cubic metre
BOX = (12.2, 2.5, 2.6)  # a forty-foot container and its clearance
TANK_TOP = 2.4
SHAFT, PROPELLER = 4.6, 4.0  # height of the propeller shaft, and radius of the propeller


def smooth(x, a: float, b: float):
    """0 before a, 1 after b, and an even curve between them."""
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- the hull


def deck_height(x):
    return DEPTH + 3.5 * smooth(x, 172, 184)


def deck_half(x):
    """Half the width of the deck."""
    bow = np.clip((np.asarray(x, float) - 150) / 50, 0, 1)
    return BEAM / 2 * (1 - 0.12 * (1 - smooth(x, 0, 25))) * (1 - bow**2.6) ** 0.8


def keel_height(x):
    """The bottom rises at the stern to leave room for the propeller."""
    return 10.3 * (1 - smooth(x, 9, 44))


def hull(x, s):
    """The port half of the hull. s runs from 0 at the keel to 1 at the deck."""
    x, s = np.broadcast_arrays(np.asarray(x, float), np.asarray(s, float))
    z = keel_height(x) + s * (deck_height(x) - keel_height(x))
    fine = np.maximum(smooth(x, 128, 200), 0.75 * (1 - smooth(x, 5, 62)))
    curve, power = 10 * (1 - fine) + 1.5 * fine, 0.5 * (1 - fine) + 0.85 * fine
    y = deck_half(x) * (1 - (1 - s) ** curve) ** power
    rake = 10 * (1 - z / deck_height(x)) * np.clip((x - 165) / 35, 0, 1) ** 1.5
    return np.stack([x - rake, y, z], -1)


def displaced_volume() -> float:
    """The room the hull takes up under water, in cubic metres."""
    x = np.linspace(0, LENGTH, 801)
    s = np.linspace(0, 1, 401)
    points = hull(x[:, None], s[None, :])
    y, z = points[..., 1], points[..., 2]
    wet = np.minimum(z, DRAUGHT)
    area = ((y[:, 1:] + y[:, :-1]) * np.diff(wet, axis=1)).sum(1)  # both halves
    return float(((area[1:] + area[:-1]) / 2 * np.diff(x)).sum())


def tonnes() -> float:
    return round(displaced_volume() * SEA_WATER, -2)


# ---------------------------------------------------------------- the model


class Yard:
    """Puts parts given in metres into a model, `unit` metres to the drawing engine's unit."""

    def __init__(self, metres: float):
        self.model, self.k, self.rng = Model(), 1 / metres, random.Random(4)

    def sheet(self, points, normals=None, **look) -> None:
        self.model.surface(np.asarray(points) * self.k, normals, **look)

    def edge(self, points) -> None:
        self.model.edges.append(np.asarray(points, float) * self.k)

    def mark(self, points) -> None:
        self.model.details.append(np.asarray(points, float) * self.k)

    def box(self, low, high, shade: float = 0.92) -> None:
        low, high = np.asarray(low, float), np.asarray(high, float)
        self.model.box((low + high) / 2 * self.k, (high - low) * self.k, shade=shade, grain=False)

    def rod(self, a, b, radius: float, end: float | None = None, **look) -> None:
        self.model.cylinder(np.asarray(a, float) * self.k, np.asarray(b, float) * self.k, radius * self.k,
                            None if end is None else end * self.k, **look)

    def boxes(self, corner, cells: set[tuple[int, int, int]]) -> None:
        """Stacked containers, only where they show. Shared edges are drawn once."""
        size = np.array(BOX)
        corner = np.asarray(corner, float)
        lines: set[tuple] = set()
        tones: dict[tuple, float] = {}
        for c in sorted(cells):
            tones[c] = self.rng.choice((1.0, 1.0, 0.95, 0.88))
            for axis in range(3):
                for side in (0, 1):
                    step = [0, 0, 0]
                    step[axis] = 2 * side - 1
                    if (c[0] + step[0], c[1] + step[1], c[2] + step[2]) in cells or (axis == 2 and not side):
                        continue
                    i, j = (axis + 1) % 3, (axis + 2) % 3
                    quad = np.zeros((2, 2, 3))
                    for a in (0, 1):
                        for b in (0, 1):
                            p = [c[0], c[1], c[2]]
                            p[axis] += side
                            p[i] += a
                            p[j] += b
                            quad[a, b] = corner + np.array(p) * size
                    normal = np.zeros(3)
                    normal[axis] = step[axis]
                    self.sheet(quad, np.broadcast_to(normal, quad.shape), shade=tones[c])
                    base = [c[0], c[1], c[2]]
                    base[axis] += side
                    for along, across in ((i, j), (j, i)):
                        for k in (0, 1):
                            p = list(base)
                            p[across] += k
                            lines.add((along, *p))
        # Join the edges that follow on from each other, to lift the pen less.
        for along, *p in sorted(lines):
            before = list(p)
            before[along] -= 1
            if (along, *before) in lines:
                continue
            end = list(p)
            while (along, *end) in lines:
                end[along] += 1
            self.edge(np.linspace(corner + np.array(p) * size, corner + np.array(end) * size, 30))


WINDOW = (28.0, 146.0)  # where the near side is cut away
BULKHEADS = (57.0, 84.6, 112.2, 139.8, 167.4)


def propeller(yard: Yard, x: float, z: float, radius: float, blades: int = 5, turn: float = 0.2, contour: str = "") -> None:
    r = np.linspace(0.18, 1, 14)[:, None]
    s = np.linspace(-1, 1, 9)[None, :]
    chord = 0.42 * np.sqrt(np.clip(1 - ((r - 0.62) / 0.5) ** 2, 0.02, 1))
    pitch = np.arctan(0.32 / r)
    for k in range(blades):
        a = 2 * math.pi * k / blades + turn + 0.35 * (r - 0.18) ** 1.5 + s * chord * np.cos(pitch) / np.maximum(r, 0.3)
        points = np.stack([x + radius * s * chord * np.sin(pitch), radius * r * np.sin(a), z + radius * r * np.cos(a)], -1)
        yard.sheet(points, shade=0.9, contour=contour, contour_gap=0.7)
        yard.edge(np.concatenate([points[:, 0], points[-1], points[::-1, -1]]))
    yard.rod((x - 0.24 * radius, 0, z), (x + 0.22 * radius, 0, z), 0.1 * radius, 0.2 * radius, steps=24)


def rudder(yard: Yard, x: float, low: float, high: float, turn: float = 0.0) -> None:
    c = np.linspace(0, 1, 16)
    half = 0.75 * 2.6 * (np.sqrt(c) * (1 - c)) + 0.05
    outline = np.concatenate([np.stack([-5.2 * c, half], -1), np.stack([-5.2 * c, -half], -1)[::-1]])
    outline = np.concatenate([outline, outline[:1]])
    spin = np.array([[math.cos(turn), math.sin(turn)], [-math.sin(turn), math.cos(turn)]])
    outline = outline @ spin + np.array([x, 0])
    walls = np.stack([np.column_stack([outline, np.full(len(outline), z)]) for z in np.linspace(low, high, 6)])
    yard.sheet(walls, shade=0.95)
    top = np.stack([walls[-1], np.broadcast_to(walls[-1].mean(0), walls[-1].shape)])
    yard.sheet(top, np.broadcast_to(vec(0, 0, 1), top.shape))
    yard.edge(walls[0])
    yard.edge(walls[-1])
    for i in (0, 15):
        yard.edge(walls[:, i])


def ship() -> Model:
    yard = Yard(30)
    v = np.linspace(0, 1, 40)

    def side(sign: int, start, stop, columns: int) -> np.ndarray:
        """A stretch of shell. Its ends may depend on the height, for the ragged cut."""
        a, b = (np.broadcast_to(np.asarray(e, float), v.shape) for e in (start, stop))
        x = a[:, None] + (b - a)[:, None] * np.linspace(0, 1, columns)[None, :]
        return hull(x, v[:, None]) * np.array([1, sign, 1])

    # The shell: all of the far side, and the near side on both ends of the window.
    ragged = 1.2 * np.sin(v * 21) + 0.8 * np.sin(v * 47 + 1)
    left, right = WINDOW[0] + ragged - 4 * v, WINDOW[1] - ragged + 5 * v
    yard.sheet(side(1, 0, LENGTH, 160))
    for start, stop, columns in ((0, left, 40), (right, LENGTH, 70)):
        yard.sheet(side(-1, start, stop, columns), flip=True)
    yard.edge(side(-1, 0, left, 2)[:, 1])
    yard.edge(side(-1, right, LENGTH, 2)[:, 0])
    # A strip of shell stays under the deck.
    top = np.linspace(0.93, 1, 5)
    strip = hull(np.linspace(WINDOW[0] - 4, WINDOW[1] + 5, 60)[None, :], top[:, None]) * np.array([1, -1, 1])
    yard.sheet(strip, flip=True)
    yard.edge(strip[0])
    ends = hull(np.zeros(40), v)
    yard.sheet(np.stack([ends, ends * np.array([1, -1, 1])]), np.broadcast_to(vec(-1, 0, 0), (2, 40, 3)))  # the transom
    for sign in (1, -1):
        yard.edge(ends * np.array([1, sign, 1]))
        yard.edge(side(sign, 0, LENGTH, 200)[-1])

    x = np.linspace(0, LENGTH, 160)
    rim = hull(x, np.ones(160))
    yard.sheet(np.stack([rim, rim * np.array([1, -1, 1])]), np.broadcast_to(vec(0, 0, 1), (2, 160, 3)))

    # The water line, on the parts of the near side that are left.
    for a, b in ((0.0, 26.5), (149.5, LENGTH)):
        x = np.linspace(a, b, 80)
        s = np.clip((DRAUGHT - keel_height(x)) / (deck_height(x) - keel_height(x)), 0, 1)
        yard.edge(hull(x, s) * np.array([1, -1, 1]) + vec(0, -0.1, 0))

    # The bulb under the bow.
    a, b = np.linspace(0, math.pi, 24)[:, None], np.linspace(0, 2 * math.pi, 33)[None, :]
    yard.sheet(np.stack([190 + 10.5 * np.cos(a) * np.ones_like(b), 2.7 * np.sin(a) * np.cos(b), 5 + 4.2 * np.sin(a) * np.sin(b)], -1),
               flip=True, contour="rows", contour_gap=0.9)

    # Inside: the double bottom with its ballast tanks, the bulkheads, and the cargo.
    shell = len(yard.model.patches)
    wall = BEAM / 2 - 2.2
    yard.box((52, -wall, 0.1), (139, wall, TANK_TOP), 1.0)  # where the bottom is flat and wide
    for x in np.arange(57.8, 138, 5.8):
        yard.edge(np.linspace((x, -wall - 0.05, 0.1), (x, -wall - 0.05, TANK_TOP), 5))
    for x in BULKHEADS[:4]:
        plate = np.array([[(x, y, z) for z in (TANK_TOP, DEPTH - 1)] for y in (-wall, wall)])
        yard.sheet(plate, np.broadcast_to(vec(-1, 0, 0), plate.shape), shade=1.0)
        yard.edge(np.linspace(plate[0, 0], plate[0, 1], 20))
    holds = {58.0: (6, 5), 85.4: (4, 6), 113.0: (6, 3)}
    for x, stacks in holds.items():
        cells = {(i, j, k) for i in range(2) for j in range(11) for k in range(min(5, stacks[i] + (j > 1)))}
        yard.boxes((x + 0.6, -wall + 0.05, TANK_TOP + 0.05), cells)

    # The engine and its shaft, under the house.
    yard.box((38, -6, 1.0), (52, 6, TANK_TOP), 1.0)
    yard.box((39, -4, TANK_TOP), (55, 4, 7.0), 1.0)
    yard.box((40, -3, 7.0), (54, 3, 11.5), 1.0)
    for x in np.arange(41.2, 53.8, 2.4):
        yard.rod((x, -1.4, 11.5), (x, -1.4, 13.6), 0.85, steps=14)
        yard.edge(np.linspace((x + 1.2, -4.02, TANK_TOP), (x + 1.2, -4.02, 7), 6))
    yard.rod((12, 0, SHAFT), (39, 0, SHAFT), 0.6, steps=14)
    yard.rod((13.5, 0, SHAFT), (34, 0, SHAFT), 1.0, 3.6, steps=24)
    propeller(yard, 11.5, SHAFT, PROPELLER)
    rudder(yard, 7.0, 0.6, 10.0)
    for patch in yard.model.patches[shell:]:
        patch.part = 1  # keep the shadow of the deck off the inside

    # On deck: the house with its bridge, the funnel, and more cargo.
    yard.box((41, -13, DEPTH), (52, 13, 41), 1.0)
    yard.box((43, -16, 41), (51.5, 16, 44.5), 1.0)
    for z in np.arange(21, 40, 3.2):
        for y in np.arange(-11, 11.1, 3.1):
            yard.edge([(40.95, y, z), (40.95, y + 1.3, z), (40.95, y + 1.3, z + 1.2), (40.95, y, z + 1.2), (40.95, y, z)])
        for x in (43.5, 48):
            yard.edge([(x, -13.05, z), (x + 1.3, -13.05, z), (x + 1.3, -13.05, z + 1.2), (x, -13.05, z + 1.2), (x, -13.05, z)])
    for a, b in (((42.95, -15, 42.4), (42.95, 15, 42.4)), ((44, -16.05, 42.4), (51, -16.05, 42.4))):
        yard.edge(np.linspace(a, b, 20))
    yard.rod((47, 0, 44.5), (47, 0, 53), 0.5, 0.25, steps=10)
    yard.edge(np.linspace((47, -3.5, 50), (47, 3.5, 50), 8))
    yard.box((33, -4, DEPTH), (39, 4, 40), 0.8)
    for x in (34.7, 37.2):
        yard.rod((x, 0, 40), (x, 0, 42.5), 0.8, steps=14)

    bays = {5.0: 3, 18.6: 4, 58.2: 6, 71.8: 6, 85.4: 5, 99.0: 6, 112.6: 5, 126.2: 5, 139.8: 4, 153.4: 3}
    for x, tiers in bays.items():
        half = min(float(deck_half(x)), float(deck_half(x + BOX[0]))) - 0.6
        across = int(2 * half / BOX[1])
        cells = set()
        tall = tiers
        for j in range(across):
            if j % 3 == 0:
                tall = max(2, tiers - yard.rng.choice((0, 0, 1, 1, 2)))
            cells |= {(0, j, k) for k in range(tall)}
        yard.boxes((x, -across * BOX[1] / 2, DEPTH + 1.2), cells)
    # The mast and the anchor gear on the forecastle.
    yard.rod((187, 0, 21.5), (187, 0, 33), 0.45, 0.2, steps=10)
    for y in (-3.5, 3.5):
        yard.box((180, y - 1.2, 21.5), (182.5, y + 1.2, 23.3), 0.8)
    return yard.model


def ripples(page: Drawing, view: View, metres: float, places) -> None:
    """Short waves on the water, where nothing hides them."""
    rng = random.Random(2)
    for x, y, long in places:
        t = np.linspace(0, 1, 30)
        p = np.stack([x + long * t, y + 0.5 * np.sin(t * long * 0.5 + rng.uniform(0, 6)), np.full(30, DRAUGHT)], -1)
        px, py, _ = view.project(p / metres)
        page.line(px + 1j * py, shake=0.05)


# ---------------------------------------------------------------- the small figures


def midship() -> np.ndarray:
    """The outline of the middle of the ship, as (y, z) points."""
    half = hull(np.full(60, 100.0), np.linspace(0, 1, 60) ** 1.8)[:, 1:]
    return np.concatenate([half, half[::-1] * np.array([-1, 1])])


def section_figure(page: Drawing, at: complex, scale: float, heel: float = 0.0, height: float = 8.0) -> tuple[complex, complex]:
    """The ship cut across the middle and leaning by `heel` degrees. `at` is where its middle meets
    the water. Returns where the weight acts, `height` above the keel, and where the water pushes."""
    from shapely import contains_xy
    from shapely.affinity import rotate, translate
    from shapely.geometry import LineString, Polygon, box

    sea = box(-50, -50, 50, DRAUGHT)
    body = Polygon(midship())
    under = body.intersection(sea).area
    spin = rotate(body, -heel, origin=(0, DRAUGHT))
    low, high = -5.0, 5.0  # sink or rise until the same water is displaced
    for _ in range(40):
        lift = (low + high) / 2
        if translate(spin, 0, lift).intersection(sea).area > under:
            low = lift
        else:
            high = lift
    body = translate(spin, 0, lift)
    push = body.intersection(sea).centroid

    def put(points) -> np.ndarray:
        """From ship to page, leaning with the ship."""
        p = np.asarray(points, float) - np.array([0, DRAUGHT])
        w = (p[:, 0] + 1j * p[:, 1]) * cmath.exp(-1j * math.radians(heel)) + 1j * lift
        return at + scale * np.conj(w)

    page.line(put(np.concatenate([midship(), midship()[:1]])), shake=0.03, twice=1.0)
    page.line(put([(-13.8, 18), (-13.8, TANK_TOP), (13.8, TANK_TOP), (13.8, 18)]), shake=0.03)
    for j in range(14):  # containers on deck
        page.line(put([(-16.25 + 2.5 * j, 19), (-16.25 + 2.5 * j, 26.8)]), shake=0.02)
    for k in range(4):
        page.line(put([(-16.25, 19 + 2.6 * k), (16.25, 19 + 2.6 * k)]), shake=0.02)

    # The water, up to the sides of the ship, and hatching in the ballast tanks.
    sides = body.intersection(LineString([(-60, DRAUGHT), (60, DRAUGHT)])).bounds
    for k, cut in enumerate((0, 1.2, 2.8)):
        gap = 0.9 * (k > 0)
        for left, right in ((-22 + cut, sides[0] - gap), (sides[2] + gap, 22 - cut)):
            page.line(at + scale * (np.linspace(left, right, 12) + 1.6j * k), shake=0.05)
    tanks = Polygon(midship()).buffer(-0.35).difference(box(-14.3, TANK_TOP - 0.4, 14.3, 40)).intersection(box(-20, 0, 20, 9))

    def inside(x: float, y: float) -> bool:
        w = ((complex(x, y) - at).conjugate() / scale - 1j * lift) * cmath.exp(1j * math.radians(heel))
        return bool(contains_xy(tanks, w.real, w.imag + DRAUGHT))

    page.hatch(inside, (at.real - 19 * scale, at.imag - 12 * scale, at.real + 19 * scale, at.imag + 14 * scale), 0.6)
    return put([(0, height)])[0], at + scale * complex(push.x, DRAUGHT - push.y)


def floating_figure(page: Drawing, at: complex, scale: float) -> None:
    """The weight in the middle, and the water pushing on all of the bottom."""
    weight, _ = section_figure(page, at, scale)
    page.arc(weight - 4j * scale, 0.7, shake=0.01, twice=1.0)
    page.arrow(weight - (4j * scale - 0.7j), weight + 1.5j * scale, 1.8)
    keel = at.imag + DRAUGHT * scale
    for y in (-11, -5.5, 0, 5.5, 11):
        page.arrow(complex(at.real + y * scale, keel + 7), complex(at.real + y * scale, keel + 1.3), 1.4)


def leaning_figure(page: Drawing, at: complex, scale: float, heel: float) -> None:
    """The push moves to the low side, and turns the ship back."""
    weight, push = section_figure(page, at, scale, heel)
    for point, end in ((weight, 5.0), (push, -7.5)):
        page.arc(point, 0.7, shake=0.01, twice=1.0)
        page.arrow(point + 0.7j * np.sign(end), point + 1j * end, 1.8)
    # The way it turns back: a bent arrow over the deck.
    a = np.linspace(math.radians(62), math.radians(100), 20)
    bend = at + 22.5 * scale * np.exp(-1j * a)
    page.line(bend, shake=0.04)
    back = (bend[-3] - bend[-1]) / abs(bend[-3] - bend[-1]) * 1.8
    page.line(np.array([bend[-1] + back * np.exp(0.42j), bend[-1], bend[-1] + back * np.exp(-0.42j)]), shake=0.03)


def screw_model() -> Model:
    yard = Yard(6)
    propeller(yard, 0, 0, PROPELLER, turn=0.35, contour="columns")
    yard.rod((0.9, 0, 0), (11, 0, 0), 0.6, steps=20, contour_gap=0.7)
    yard.rod((3.2, 0, 0), (6.5, 0, 0), 1.0, 1.5, steps=24)
    rudder(yard, -4.4, -4.6, 5.0, turn=0.0)
    yard.rod((-5.6, 0, 5.0), (-5.6, 0, 7.4), 0.45, steps=14)
    return yard.model


def cargo_ship() -> Drawing:
    page = Drawing(seed=8)
    around, above = math.radians(-130), math.radians(21)
    target = vec(88, 0, 14) / 30
    eye = target + 10.5 * vec(math.cos(around) * math.cos(above), math.sin(around) * math.cos(above), math.sin(above))
    view = View(eye, target, 19.6, (72.5, 73.5))
    page.model(ship(), view, (12.5, 28, 127, 116))
    ripples(page, view, 30, ((201, -9, 14), (204, -3, 16), (208, 5, 13)))

    note(page, 13, 19.5, 114, "A city afloat", 5)
    note(page, 13, 27, 114, "Push enough water aside, and even steel will float", 2.5, heavy=True)

    def at(x: float, y: float, z: float) -> complex:
        return spot(view, x / 30, y / 30, z / 30)

    names = (  # name, what it is, where, what the line points at, where the line starts
        ("Bridge", "the crew steers here", 13 + 38j, at(43.5, 5, 44.5), 16 + 7.5j),
        ("Containers", "each as long as a bus", 66 + 38j, at(92, -4, 31.5), 9 + 7.5j),
        ("Bulb", "calms the wave", 95 + 84j, at(197, -1, 4), 17 - 4.4j),
        ("Hold", "more cargo below", 90 + 97.5j, at(118, -14, 7), 1 - 4.4j),
        ("Ballast tanks", "water, for balance", 83 + 111j, at(90, -14, 1.2), 1 - 4.4j),
        ("Engine", "tall as a house", 46 + 111j, at(46, -4, 5), 3 - 4.4j),
        ("Propeller", f"{2 * PROPELLER:.0f} metres wide", 13 + 111j, at(11.5, -2, 3), 13 - 4.4j),
    )
    for name, what, where, to, leave in names:
        label(page, name, where, to, leave=leave)
        note(page, where.real, where.imag + 6.2, 46, what)

    top = 126
    for x, title, text in (
        (13, "It floats", "The sea pushes up with the weight of the water moved aside."),
        (52, "It stays level", "Leaning moves the push to the low side. It turns the ship back."),
        (91, "It moves", "The propeller throws water back, so the ship goes forward."),
    ):
        note(page, x, top, 38, title, 3.2)
        note(page, x, top + 45.5, 36, text)
    floating_figure(page, complex(29.5, top + 22), 0.7)
    leaning_figure(page, complex(69, top + 22), 0.7, 22)
    page.model(screw_model(), View((-9, -11, 5), (0.35, 0, 0), 10.5, (109, top + 19)), (91, top + 3, 127, top + 35), detail=0.8, resolution=10)
    page.arrow(complex(114, top + 9), complex(124, top + 6), 1.8)
    for x, y, force in ((24.6, 145.6, "weight"), (26.6, 165.3, "push"), (71.2, 149.2, "push"), (63.5, 161.2, "weight")):
        note(page, x, y, 12, force, 1.95)
    note(page, 104, top + 10.5, 9.5, "ship")
    page.arrow(complex(122, top + 32.5), complex(112, top + 35.5), 1.8)
    note(page, 98.5, top + 37, 14, "water")

    note(page, 13, 197, 114, f"{round(displaced_volume(), -2):,.0f} cubic metres of sea = {tonnes():,.0f} tonnes of ship".replace(",", " "), 2.5)
    note(page, 13, 202.6, 114, "A ship weighs as much as the water it pushes aside")
    return page


if __name__ == "__main__":
    file = Path(__file__).parent / "ship.svg"
    save(cargo_ship(), file)
    print(file)
