"""A notebook page of a real CAD model: a hand-cranked planetary gearbox, taken apart.

All sizes are those of the printed gearbox, in mm: module 1.5, 18-tooth sun and planets, 54-tooth ring.

    python examples/gearbox.py
    penplot svg examples/gearbox.svg --scale 1 -c neptune4pro.toml -o gearbox.gcode
"""

from __future__ import annotations

import cmath
import math
from pathlib import Path

import numpy as np

from notebook import label, note, polar, save, spot
from sketch import Drawing, Model, Patch, View, unit, vec

UNIT = 1 / 25  # the drawing engine likes models a few units across
MODULE, SUN, PLANET, RING = 1.5, 18, 18, 54
PRESSURE = math.radians(20)
BACKLASH = 0.15
CENTERS = MODULE * (SUN + PLANET) / 2
RADIUS, BORE = 51.0, 44.0


# ---------------------------------------------------------------- outlines, as closed (x, y) loops


def involute_gear(teeth: int, internal: bool = False) -> np.ndarray:
    """The outline of a gear with a tooth at angle 0. For a ring gear, the outline of its hole."""
    pitch = MODULE * teeth / 2
    base = pitch * math.cos(PRESSURE)
    tip, root = (pitch + 1.25 * MODULE, pitch - MODULE) if internal else (pitch + MODULE, pitch - 1.25 * MODULE)
    thickness = math.pi * MODULE / 2 + (BACKLASH if internal else -BACKLASH)

    def involute(r: float) -> float:
        a = math.acos(min(1.0, base / r))
        return math.tan(a) - a

    def half(r: float) -> float:
        return thickness / (2 * pitch) + involute(pitch) - involute(max(r, base))

    flank = [(-half(r), r) for r in np.linspace(max(root, base), tip, 7)]
    if root < base:
        flank.insert(0, (-half(base), root))
    tooth = flank + [(-a, r) for a, r in reversed(flank)]
    return np.array([(r * math.cos(a + i * 2 * math.pi / teeth), r * math.sin(a + i * 2 * math.pi / teeth))
                     for i in range(teeth) for a, r in tooth] + [(tooth[0][1] * math.cos(tooth[0][0]), tooth[0][1] * math.sin(tooth[0][0]))])


def circle(radius: float, steps: int = 72) -> np.ndarray:
    a = np.linspace(0, 2 * math.pi, steps + 1)
    return radius * np.stack([np.cos(a), np.sin(a)], -1)


def hexagon(across_flats: float) -> np.ndarray:
    a = np.linspace(0, 2 * math.pi, 7)
    return across_flats / math.sqrt(3) * np.stack([np.cos(a), np.sin(a)], -1)


def fluted(radius: float = RADIUS, flutes: int = 24, flute: float = 1.5) -> np.ndarray:
    """The rim of housing and lid, with half-round grooves for the fingers."""
    a = np.linspace(0, 2 * math.pi, 1441) + math.pi / flutes / 2
    off = radius * np.abs((a % (2 * math.pi / flutes)) - math.pi / flutes)
    r = radius - np.sqrt(np.maximum(flute**2 - off**2, 0))
    keep = np.flatnonzero((off < flute * 1.25) | (np.arange(len(a)) % 5 == 0))
    return np.stack([r * np.cos(a), r * np.sin(a)], -1)[np.union1d(keep, [0, len(a) - 1])]


def slotted(radius: float, deeper: float, degrees: float, outwards: int = 1) -> np.ndarray:
    """A circle that steps out by `deeper` at three places, for the twist-lock."""
    points = []
    for k in range(3):
        c, h = math.radians(120 * k), math.radians(degrees / 2)
        for lo, hi, r in ((-h, h, radius + outwards * deeper), (h, math.radians(120) - h, radius)):
            points += [(r * math.cos(c + a), r * math.sin(c + a)) for a in np.linspace(lo, hi, max(5, int((hi - lo) / 0.09)))]
    return np.array(points + points[:1])


# ---------------------------------------------------------------- solids


class Part:
    """Builds flat-topped solids into a model, at a height and a turn of their own."""

    def __init__(self, model: Model, number: int, z: float, x: float = 0, y: float = 0, turn: float = 0):
        self.model, self.number, self.origin, self.turn = model, number, vec(x, y, z), turn

    def place(self, xy: np.ndarray, z) -> np.ndarray:
        c, s = math.cos(self.turn), math.sin(self.turn)
        x, y = xy[..., 0], xy[..., 1]
        return (np.stack([c * x - s * y, s * x + c * y, np.broadcast_to(z, x.shape)], -1) + self.origin) * UNIT

    def _add(self, points: np.ndarray, normals: np.ndarray, **look) -> None:
        self.model.patches.append(Patch(points, normals, part=self.number, **look))

    def wall(self, loop: np.ndarray, z0: float, z1: float, inside: bool = False, edges: bool = True, **look) -> None:
        """The upright side of an outline that runs anticlockwise."""
        step = np.diff(loop, axis=0)
        step = unit(step[np.linalg.norm(step, axis=1) > 1e-9])
        loop = loop[np.concatenate([[True], np.linalg.norm(np.diff(loop, axis=0), axis=1) > 1e-9])]
        turn = (step * np.roll(step, 1, axis=0)).sum(-1)
        sharp = np.flatnonzero(turn < math.cos(0.45))
        cuts = np.unique(np.concatenate([[0], sharp, [len(step)]]))
        out = np.stack([step[:, 1], -step[:, 0]], -1) * (-1 if inside else 1)
        for a, b in zip(cuts[:-1], cuts[1:]):
            n = out[a:b]
            n = unit(np.concatenate([n[:1], n[:-1] + n[1:], n[-1:]]))
            if a == 0 and b == len(step):
                n[0] = n[-1] = unit(n[0] + n[-1])
            run = loop[a : b + 1]
            levels = np.linspace(z0, z1, 5)
            points = np.array([self.place(run, z) for z in levels])
            normals = np.broadcast_to(self.place(n, 0) - self.place(np.zeros_like(n), 0), points.shape)
            self._add(points, unit(normals), **look)
        for i in sharp:
            self.model.edges.append(np.linspace(self.place(loop[i], z0), self.place(loop[i], z1), 12))
        if edges:
            self.model.edges += [self.place(loop, z0), self.place(loop, z1)]

    def face(self, outer: np.ndarray, inner: np.ndarray, z: float, **look) -> None:
        """A flat face between two lines with the same number of points."""
        points = self.place(np.stack([outer, inner]), z)
        self._add(points, np.broadcast_to(vec(0, 0, 1), points.shape), **look)

    def solid(self, outer: np.ndarray, z0: float, z1: float, hole: float = 0.0, **look) -> None:
        """An upright solid. Its top is drawn from the outline in to a round hole or to the middle."""
        self.wall(outer, z0, z1, **look)
        inner = hole * unit(outer) if hole else outer * 0
        self.face(outer, inner, z1, **{k: v for k, v in look.items() if k == "shade"})
        if hole:
            self.wall(circle(hole), z1 - 3, z1, inside=True, shade=0.6)

    def socket(self, outline: np.ndarray, z: float, x: float = 0, y: float = 0) -> None:
        """A dark hole in a face."""
        outline = outline + np.array([x, y])
        self.face(outline, outline * 0 + np.array([x, y]), z + 0.05, shade=0.12)
        self.model.edges.append(self.place(outline, z + 0.06))

    def bar(self, x: np.ndarray, half: np.ndarray, z0: float, z1: float) -> None:
        """A flat bar along x, with its half width at each x."""
        low, high = np.stack([x, -half], -1), np.stack([x, half], -1)
        self.wall(np.concatenate([low, high[::-1], low[:1]]), z0, z1)
        self.face(low, high, z1)


HEIGHTS = {"housing": 0, "gears": 66, "carrier": 125, "lid": 170, "pointer": 197, "crank": 213}
POINTER_TURN, CRANK_TURN = math.radians(8), math.radians(200)


def exploded() -> Model:
    m = Model()
    p = Part(m, 0, HEIGHTS["housing"])
    rim = fluted()
    p.wall(rim, 0, 23.4)
    at = np.arctan2(rim[:, 1], rim[:, 0])
    ring = involute_gear(RING, internal=True)
    slots = slotted(BORE, 2.4, 16)
    p.face(_match(rim, slots), slots, 23.4)
    p.wall(slots, 17.1, 23.4, inside=True)
    p.face(_match(slots, ring), ring, 17.1)
    p.wall(ring, 3, 17.1, inside=True)
    p.face(ring, ring * 0, 3)
    p.solid(circle(1.7, 20), 3, 4.6)
    for k in range(3):  # the groove that the lid turns into
        a = np.radians(120 * k + np.linspace(8, 43, 24))
        for z in (17.6, 20.4):
            m.edges.append(p.place((BORE - 0.05) * np.stack([np.cos(a), np.sin(a)], -1), z))

    gear = involute_gear(SUN)
    p = Part(m, 1, HEIGHTS["gears"], turn=math.pi / SUN)
    p.solid(gear, 0, 10)
    p.solid(circle(4, 32), 10, 31.2, contour="rows", contour_gap=0.7)
    p.solid(hexagon(6.5), 31.2, 37.7)
    for k in range(3):
        a = 2 * math.pi * k / 3
        p = Part(m, 2 + k, HEIGHTS["gears"], CENTERS * math.cos(a), CENTERS * math.sin(a), a)
        p.solid(gear, 0, 10)
        p.solid(circle(2.5, 24), 10, 13.2)

    p = Part(m, 5, HEIGHTS["carrier"])
    p.solid(circle(36), 0, 3.3)
    for k in range(3):
        a = 2 * math.pi * k / 3
        p.socket(circle(2.65, 24), 3.3, CENTERS * math.cos(a), CENTERS * math.sin(a))
    p.solid(circle(7.5, 40), 3.3, 13.8, contour="rows", contour_gap=0.7)
    p.solid(hexagon(12), 13.8, 18.8)
    p.socket(circle(4.15, 32), 18.8)

    p = Part(m, 6, HEIGHTS["lid"])
    p.wall(slotted(BORE - 0.15, 2.35, 12), 0, 1.0)
    p.wall(circle(BORE - 0.15), 1.0, 6.1)
    rim = fluted()
    p.wall(rim, 6.1, 9.1)
    p.face(rim, 7.65 * unit(rim), 9.1)
    p.wall(circle(7.65, 40), 0, 9.1, inside=True, shade=0.5)
    for k in range(12):
        a, long = math.radians(30 * k + 15), 8 if k == 0 else 4
        d, across = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)]) * 0.6
        corners = [d * (RADIUS - 4) + across, d * (RADIUS - 4 - long) + across, d * (RADIUS - 4 - long) - across, d * (RADIUS - 4) - across]
        m.edges.append(p.place(np.array([*corners, corners[0]]), 9.12))

    p = Part(m, 7, HEIGHTS["pointer"], turn=POINTER_TURN)
    x = np.concatenate([10 * np.cos(np.linspace(math.pi, math.asin(0.3), 26)), [40, 40, 48]])
    p.bar(x, np.concatenate([10 * np.sin(np.linspace(math.pi, math.asin(0.3), 26)), [3, 6, 0]]), 0, 5)
    p.socket(hexagon(12.06), 5)

    p = Part(m, 8, HEIGHTS["crank"], turn=CRANK_TURN)
    hub, end = np.linspace(math.pi, math.asin(5 / 8), 24), np.linspace(math.pi - math.asin(5 / 7), 0, 24)
    p.bar(np.concatenate([8 * np.cos(hub), 36 + 7 * np.cos(end)]), np.concatenate([8 * np.sin(hub), 7 * np.sin(end)]), 0, 5)
    p.socket(hexagon(6.56), 5)
    p = Part(m, 8, HEIGHTS["crank"], 36 * math.cos(CRANK_TURN), 36 * math.sin(CRANK_TURN))
    p.solid(circle(4.5, 32), 5, 27, contour="rows", contour_gap=0.7)

    # The lines along which it all comes together.
    def axis(x: float, y: float, low: float, high: float) -> None:
        for z in np.arange(low, high, 5.0):
            m.edges.append(np.linspace(vec(x, y, z), vec(x, y, min(z + 2.8, high)), 8) * UNIT)

    for low, high in ((4.6, 66), (103.7, 125), (143.8, 170), (179.1, 197), (202, 213), (218, 246)):
        axis(0, 0, low, high)
    for k in range(3):
        a = 2 * math.pi * k / 3
        axis(CENTERS * math.cos(a), CENTERS * math.sin(a), HEIGHTS["gears"] + 13.2, HEIGHTS["carrier"])
    return m


def _match(outline: np.ndarray, other: np.ndarray) -> np.ndarray:
    """The points of one outline in the directions of another's points."""
    a, r = np.arctan2(outline[:, 1], outline[:, 0]) % (2 * math.pi), np.linalg.norm(outline, axis=1)
    order = np.argsort(a)
    return np.interp(np.arctan2(other[:, 1], other[:, 0]) % (2 * math.pi), a[order], r[order], period=2 * math.pi)[:, None] * unit(other)


# ---------------------------------------------------------------- the flat figures


def gear_loops() -> dict[str, list[np.ndarray]]:
    """The gears in place, seen from above."""
    def turned(loop, a, x=0.0, y=0.0):
        c, s = math.cos(a), math.sin(a)
        return loop @ np.array([[c, s], [-s, c]]) + np.array([x, y])

    gear = involute_gear(SUN)
    at = [2 * math.pi * k / 3 + math.pi / 2 for k in range(3)]
    return {
        "ring": [turned(involute_gear(RING, internal=True), math.pi / 2)],
        "sun": [turned(gear, math.pi / 2 + math.pi / SUN)],
        "planets": [turned(gear, a, CENTERS * math.cos(a), CENTERS * math.sin(a)) for a in at],
    }


def plan_figure(page: Drawing, c: complex, scale: float) -> None:
    from shapely import contains_xy
    from shapely.geometry import Polygon

    def on_page(loop):
        return c + scale * (loop[:, 0] - 1j * loop[:, 1])

    loops, rim = gear_loops(), fluted()
    for loop in (rim, *loops["ring"], *loops["sun"], *loops["planets"]):
        page.line(on_page(loop), shake=0.025)
    solid = Polygon(rim).difference(Polygon(loops["ring"][0]))
    solid = solid.buffer(-0.5)
    sun = Polygon(loops["sun"][0]).buffer(-0.5)
    r = scale * RADIUS
    for shape, angle, gap in ((solid, 48, 0.8), (sun, -48, 0.8)):
        page.hatch(lambda x, y: contains_xy(shape, (x - c.real) / scale, (c.imag - y) / scale),
                   (c.real - r, c.imag - r, c.real + r, c.imag + r), gap, angle)
    for k in range(3):
        a = 2 * math.pi * k / 3 + math.pi / 2
        at = polar(c, scale * CENTERS, a)
        page.arc(at, scale * 2.5, shake=0.02)
    n = 40  # the circle the planets travel on
    for k in range(n):
        page.arc(c, scale * CENTERS, 2 * math.pi * k / n, 2 * math.pi * (k + 0.5) / n, shake=0.01)


def speed_figure(page: Drawing, c: complex, r: float) -> None:
    """One planet between ring and sun, and how fast its bottom, middle and top move."""
    v = 15.0
    page.arc(c, r, twice=1.0, shake=0.05)
    page.arc(c, 0.7, shake=0.02)
    for center, radius, spread in ((c + 2j * r, r, 0.95), (c + 2j * r, 3 * r, 0.42)):
        page.arc(center, radius, math.pi / 2 - spread, math.pi / 2 + spread, twice=1.0, shake=0.05)
    for k in np.linspace(-0.4, 0.4, 15):  # the ring is fixed
        at = polar(c + 2j * r, 3 * r, math.pi / 2 + k)
        page.segment(at, at + 1.7 * cmath.exp(-0.8j), overshoot=0.2, shake=0.03)
    page.arrow(c + 1j * r, c + v + 1j * r)
    page.arrow(c + 0.7, c + v / 2)
    page.dashes(c - 1j * r, c + v + 1j * r, 0.9)
    note(page, c.real + v + 1, c.imag + r + 0.9, 8, "v", 2.4)
    note(page, c.real + v / 2 + 1.9, c.imag + 0.9, 10, "v/2", 2.4)


def gearbox() -> Drawing:
    page = Drawing(seed=6)
    middle = 123 * UNIT
    around, above = math.radians(-70), math.radians(26)
    direction = vec(math.cos(around) * math.cos(above), math.sin(around) * math.cos(above), math.sin(above))
    view = View(vec(0, 0, middle) + 45 * direction, (0, 0, middle), 12.6, (56, 92.8))
    page.model(exploded(), view, (12.5, 29, 127, 163), ground=0.0)

    note(page, 13, 19.5, 114, "One sun, three planets", 5, heavy=True)
    note(page, 13, 27, 114, "Small turns, added up, move great things", 2.5)

    def at(part: str, x: float, y: float, z: float) -> complex:
        return spot(view, x * UNIT, y * UNIT, (HEIGHTS[part] + z) * UNIT)

    names = (
        ("Crank", "turn four times", 41, at("crank", 5, 0, 5)),
        ("Pointer", "turns once", 55, at("pointer", 32, 4.5, 5)),
        ("Lid", "twists to lock", 70, at("lid", 44, 0, 9.1)),
        ("Carrier", "holds planets", 85, at("carrier", 31, 5, 3.3)),
        ("Sun", "fits the crank", 100, at("gears", 3, -1, 34)),
        ("Planets", "18 teeth each", 115, at("gears", 34, 4, 10)),
        ("Ring", "54 teeth, fixed", 130, at("housing", 45, 10, 23.4)),
    )
    for name, what, y, to in names:
        label(page, name, complex(93, y), to)
        note(page, 93, y + 6.2, 34.6, what)
    note(page, 13, 97, 22, "Prints flat. No screws, no glue.")

    plan_figure(page, complex(31, 186), 0.35)
    note(page, 13, 166, 40, "From above")
    speed_figure(page, complex(64, 183), 8.0)
    for x, y, what in ((52.5, 172, "ring"), (59.1, 188, "planet"), (61.4, 196, "sun")):
        note(page, x, y, 14, what, 1.95)
    note(page, 90, 173, 37.6, "A planet's centre moves at half the speed of the sun's teeth, on a circle twice as wide.")
    note(page, 90, 167, 37, "Why four", 3.5)
    note(page, 90, 202, 37, "1 + 54/18 = 4", 3.2)
    return page


if __name__ == "__main__":
    file = Path(__file__).parent / "gearbox.svg"
    save(gearbox(), file, spot=15)
    print(file)
