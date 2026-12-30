"""A notebook page on the engineering of the Empire State Building, as it was finished in 1931.

Sizes are in metres. x runs east along 34th Street, y north and z up from the street.

    python examples/empire.py
    penplot svg examples/empire.svg --scale 1 -c neptune4pro.toml -o empire.gcode
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np

from notebook import note, save, spot
from sketch import Drawing, Model, View, frame, vec
from ship import Yard

ROOF, TOP = 320.0, 381.0  # the 86th floor, and the tip of the mast
STOREY = ROOF / 85
BASE = (129.2, 57.0)
TONNES, STEEL_TONNES, COLUMNS = 331_000, 52_000, 210  # 365,000 and 57,000 short tons
# Blocks from the street up: the floor each one ends at, its length and its width. The floors
# and the base are the real ones; the lengths and widths above the base are estimates.
BLOCKS = ((6, *BASE), (21, 98, 50), (25, 88, 50), (30, 76, 46), (72, 57, 41), (81, 51, 35), (86, 43, 29))
ROCK = -17.0  # where the columns stand
BAY = 5.8

CUT = (39, 65)  # floors where the wall is left out
SOUTH, EAST = 1.6, 1.9  # how light the two near walls are: one with no hatching, one with a single layer
MIDDLE = 3.0  # x where the cut in the south wall starts


def height(floor: float) -> float:
    return (floor - 1) * STOREY


def ragged(t, size: float = 1.0):
    return size * (np.sin(t * 1.9) + 0.6 * np.sin(t * 4.3 + 1))


def tower() -> Model:
    yard = Yard(50)
    low = 0.0
    for floor, long, wide in BLOCKS:
        high = height(floor)
        cut = floor == 72
        block(yard, long / 2, wide / 2, low, high, cut)
        low = high
    skeleton(yard, 57 / 2, 41 / 2)
    mast(yard)
    ground(yard)
    return yard.model


def block(yard: Yard, a: float, b: float, low: float, high: float, cut: bool) -> None:
    """A block with stone piers from bottom to top, and windows between them."""
    if not cut:
        yard.box((-a, -b, low), (a, b, high), SOUTH)
        yard.model.patches[-6].shade = EAST  # the first of a box's six faces
    else:
        z0, z1 = height(CUT[0]), height(CUT[1])

        def wall(corners, normal, shade: float) -> None:
            quad = np.array(corners, float).reshape(2, 2, 3)
            yard.sheet(quad, np.broadcast_to(vec(*normal), quad.shape), shade=shade)

        for bottom, top in ((low, z0), (z1, high)):
            wall([(-a, -b, bottom), (-a, -b, top), (a, -b, bottom), (a, -b, top)], (0, -1, 0), SOUTH)
            wall([(a, -b, bottom), (a, -b, top), (a, b, bottom), (a, b, top)], (1, 0, 0), EAST)
            for x, y in ((a, -b), (a, b)):
                yard.edge(np.linspace((x, y, bottom), (x, y, top), 30))
        roof = np.array([[(-a, -b, high), (-a, b, high)], [(a, -b, high), (a, b, high)]])
        yard.sheet(roof, np.broadcast_to(vec(0, 0, 1), roof.shape))
        yard.edge(np.linspace((-a, -b, low), (-a, -b, high), 60))
        yard.edge([(-a, -b, high), (a, -b, high), (a, b, high)])
        z = np.linspace(z0, z1, 40)  # the broken edge of the stone
        x = MIDDLE + ragged(z / 9, 0.8)
        south = np.stack([np.stack([np.full(40, -a), np.full(40, -b), z], -1), np.stack([x, np.full(40, -b), z], -1)])
        yard.sheet(south, np.broadcast_to(vec(0, -1, 0), south.shape), shade=SOUTH)
        yard.edge(south[1])
        for level in (z0, z1):
            yard.edge(np.linspace((MIDDLE, -b, level), (a, -b, level), 30))
            yard.edge(np.linspace((a, -b, level), (a, b, level), 30))
    for face, half, other in (("south", a, b), ("east", b, a)):
        count = round(2 * half / BAY)
        for i in range(count):
            for side in (0.27, 0.73) if face == "south" else (0.5,):  # the edges of a column of windows
                s = -half + 2 * half * (i + side) / count
                parts = [(low, high)]
                if cut and (face == "east" or s > MIDDLE - 1):
                    parts = [(low, height(CUT[0])), (height(CUT[1]), high)]
                for z0, z1 in parts:
                    p, q = ((s, -other - 0.05), (s, -other - 0.05)) if face == "south" else ((other + 0.05, s),) * 2
                    yard.edge(np.linspace((*p, z0 + 0.8), (*q, z1 - 2.5), 30))


def skeleton(yard: Yard, a: float, b: float) -> None:
    """The steel behind the wall: columns, a floor on every storey, and the lift shafts."""
    first = len(yard.model.patches)
    z0, z1 = height(CUT[0]), height(CUT[1])
    core = np.array([[(-a + 9, -b + 9, z0), (-a + 9, -b + 9, z1)], [(a - 9, -b + 9, z0), (a - 9, -b + 9, z1)]])
    yard.sheet(core, np.broadcast_to(vec(0, -1, 0), core.shape), shade=3)
    core = np.array([[(a - 9, -b + 9, z0), (a - 9, -b + 9, z1)], [(a - 9, b, z0), (a - 9, b, z1)]])
    yard.sheet(core, np.broadcast_to(vec(1, 0, 0), core.shape), shade=3)
    for floor in range(CUT[0], CUT[1]):
        z = height(floor)
        slab = np.array([[(-a, -b, z), (-a, b, z)], [(a, -b, z), (a, b, z)]])
        yard.sheet(slab, np.broadcast_to(vec(0, 0, 1), slab.shape), shade=3)
        if floor > CUT[0] and floor % 2:  # a line for every other floor, or they would run together
            yard.edge(np.linspace((MIDDLE + ragged(z / 9, 0.8), -b, z), (a, -b, z), 30))
            yard.edge(np.linspace((a, -b, z), (a, b, z), 30))
    for i in np.linspace(a, -a, round(2 * a / BAY) + 1):
        if i > MIDDLE + 1:
            yard.edge(np.linspace((i, -b - 0.1, z0), (i, -b - 0.1, z1), 40))
    for j in np.linspace(-b, b, round(2 * b / BAY) + 1)[1:]:
        yard.edge(np.linspace((a + 0.1, j, z0), (a + 0.1, j, z1), 40))
    for patch in yard.model.patches[first:]:
        patch.part = 1  # keep the shadow of the floors above off the frame


def mast(yard: Yard) -> None:
    yard.box((-14, -11, ROOF), (14, 11, ROOF + 5), 1.0)
    yard.box((-9, -9, ROOF + 5), (9, 9, ROOF + 12), 1.0)
    yard.rod((0, 0, ROOF + 12), (0, 0, ROOF + 44), 5.0, 4.6, steps=32)
    for turn in range(4):  # the wings that brace it
        c, s = math.cos(turn * math.pi / 2), math.sin(turn * math.pi / 2)
        yard.box(np.minimum((4 * c - 0.9 * abs(s), 4 * s - 0.9 * abs(c), 0), (7.5 * c + 0.9 * abs(s), 7.5 * s + 0.9 * abs(c), 0)) + vec(0, 0, ROOF + 12),
                 np.maximum((4 * c - 0.9 * abs(s), 4 * s - 0.9 * abs(c), 0), (7.5 * c + 0.9 * abs(s), 7.5 * s + 0.9 * abs(c), 0)) + vec(0, 0, ROOF + 34), 1.0)
    yard.rod((0, 0, ROOF + 44), (0, 0, ROOF + 47), 6.0, 5.6, steps=32)
    yard.rod((0, 0, ROOF + 47), (0, 0, ROOF + 54), 4.4, 1.6, steps=32)
    yard.rod((0, 0, ROOF + 54), (0, 0, TOP), 0.7, 0.2, steps=10)


def ground(yard: Yard) -> None:
    """The street and the earth under it, cut off along the building's two near walls."""
    a, b = BASE[0] / 2, BASE[1] / 2
    left, back = -a - 16, b + 16
    street = np.array([[(left, -b, 0), (left, back, 0)], [(a, -b, 0), (a, back, 0)]])
    yard.sheet(street, np.broadcast_to(vec(0, 0, 1), street.shape), shade=6)
    walls = (([(s, -b) for s in np.linspace(left, a, 120)], vec(0, -1, 0)), ([(a, s) for s in np.linspace(-b, back, 60)], vec(1, 0, 0)))
    for number, (line, normal) in enumerate(walls):
        line = np.array(line)
        s = line.sum(1)
        bottom = ROCK - 9 + ragged(s / 5, 1.6)
        sheet = np.stack([np.column_stack([line, np.zeros(len(line))]), np.column_stack([line, bottom])])
        yard.sheet(sheet, np.broadcast_to(normal, sheet.shape), shade=6)
        yard.edge(sheet[0])
        yard.edge(sheet[1])
        out = normal[:2] * 0.05
        yard.edge(np.column_stack([line + out, np.full(len(line), ROCK - 0.3)]))
        for i in range(2, len(line) - 6, 5):  # the usual marks for rock
            p, q = line[i] + out, line[i + 2 + i % 3] + out
            z = ROCK - 1.2 - i % 2
            yard.edge(np.linspace((*p, z), (*q, z - 4.5), 6))
        inside = np.linspace(-a, a, 17) if number == 0 else np.linspace(-b, b, 8)
        for p in inside:
            foot = np.array([p, -b]) if number == 0 else np.array([a, p])
            along = np.array([1.0, 0]) if number == 0 else np.array([0, 1.0])
            yard.edge(np.linspace((*(foot + out), 0), (*(foot + out), ROCK), 10))
            yard.edge(np.linspace((*(foot + out - 1.6 * along), ROCK), (*(foot + out + 1.6 * along), ROCK), 4))
    yard.edge(np.linspace((-a, -b - 0.05, -5), (a, -b - 0.05, -5), 60))
    yard.edge(np.linspace((a + 0.05, -b, -5), (a + 0.05, b, -5), 40))


# ---------------------------------------------------------------- the small figures


def joint() -> Model:
    """Two girders riveted to a column."""
    yard = Yard(0.5)
    h, w, t = 0.36, 0.42, 0.05  # the column's depth, width and plate
    for x in (-h / 2 - t, h / 2):
        yard.box((x, -w / 2, -1.02), (x + t, w / 2, 1.02), 1.0)
    yard.box((-h / 2, -t / 2, -1.02), (h / 2, t / 2, 1.02), 1.0)
    face = h / 2 + t
    for side in (-1, 1):
        def bar(x0, x1, y0, y1, z0, z1, shade=1.0):
            yard.box((min(side * x0, side * x1), y0, z0), (max(side * x0, side * x1), y1, z1), shade)
        end = face + 1.05
        bar(face + 0.02, end, -0.02, 0.02, -0.3, 0.3)
        for z in (-0.3, 0.26):
            bar(face + 0.02, end, -0.15, 0.15, z, z + 0.04)
        for z, dz in ((0.3, 1), (-0.3, -1)):  # angles above and below, which stop it turning
            bar(face, face + 0.3, -0.15, 0.15, *sorted((z, z + 0.04 * dz)), 0.9)
            bar(face, face + 0.04, -0.15, 0.15, *sorted((z, z + 0.3 * dz)), 0.9)
        bar(face, face + 0.16, -0.06, -0.02, -0.24, 0.24, 0.9)
        for z in (-0.18, -0.06, 0.06, 0.18):
            rivet(yard, (side * (face + 0.1), -0.06, z), (0, -1, 0))
        for y in (-0.09, 0.09):
            for x in (face + 0.13, face + 0.23):
                rivet(yard, (side * x, y, 0.34), (0, 0, 1))
            for z in (0.42, 0.53, -0.42, -0.53):
                rivet(yard, (side * (face + 0.04), y, z), (side, 0, 0))
    return yard.model


def rivet(yard: Yard, at, out, radius: float = 0.028) -> None:
    at, out = np.asarray(at, float), np.asarray(out, float)
    u, v, w = frame(out)
    t = np.linspace(0, 2 * np.pi, 13)[:, None]
    yard.edge(at + 0.01 * w + radius * (np.cos(t) * u + np.sin(t) * v))


def sway_figure(page: Drawing, at: complex, width: float, storey: float, lean: float, stiff: bool) -> None:
    """Three storeys pushed from the left. `at` is the foot of the left column."""
    t = np.linspace(0, 1, 24)
    for side in (0, 1):
        for k in range(3):
            shape = (3 * t**2 - 2 * t**3) if stiff else t
            page.line(at + width * side + lean * (k + shape) - 1j * storey * (k + t), shake=0.02, twice=1.0 if stiff else 0.3)
    for k in range(1, 4):
        left = at + lean * k - 1j * storey * k
        page.line(left + width * t, shake=0.02, twice=1.0 if stiff else 0.3)
        for side in (0, 1):
            corner = left + width * side
            if stiff:
                inward = 1 - 2 * side
                for size in (0.5, 0.8, 1.1):
                    page.line(np.array([corner + size * inward, corner + 1j * size]), shake=0.01)
            else:
                page.arc(corner, 0.55, shake=0.01)
                if k == 1:
                    page.arc(at + width * side, 0.55, shake=0.01)
    for side in (0, 1):
        foot = at + width * side
        page.line(np.array([foot - 1.5, foot + 1.5]), shake=0.02, twice=1.0)
    for k in range(3):
        y = at - 1j * storey * (k + 0.75)
        page.arrow(y + lean * (k + 0.75) - 6.5, y + lean * (k + 0.75) - 1.3, 1.3)


def lift_figure(page: Drawing, at: complex, scale: float) -> None:
    """The building cut open, with lift shafts that end where it steps back."""
    left, right = [], []
    low = 0.0
    for floor, long, _ in BLOCKS:
        for z in (low, height(floor)):
            left.append(complex(-long / 2, -z))
            right.append(complex(long / 2, -z))
        low = height(floor)
    page.line(at + scale * np.array([*left, *right[::-1]]), shake=0.03, twice=1.0)
    page.line(at + scale * np.array([-80, 80]), shake=0.04, twice=1.0)
    for x, floor in ((4, 80), (12, 66), (20, 29), (28, 24), (36, 20)):
        for side in (-1, 1):
            foot, top = at + scale * side * x, at + scale * complex(side * x, -height(floor))
            page.line(np.array([foot - 0.28, top - 0.28, top + 0.28, foot + 0.28]), shake=0.01)


def tonnes_on_each_column() -> int:
    """On average, to the nearest hundred."""
    return round(TONNES / COLUMNS / 100) * 100


def empire_state() -> Drawing:
    page = Drawing(seed=5)
    around, above = math.radians(-57), math.radians(11)
    target = vec(0, 0, 178) / 50
    eye = target + 30 * vec(math.cos(around) * math.cos(above), math.sin(around) * math.cos(above), math.sin(above))
    view = View(eye, target, 17.7, (56, 108))
    page.model(tower(), view, (15, 33, 88, 189), resolution=9, detail=0.9)

    def at(x: float, y: float, z: float) -> complex:
        return spot(view, x / 50, y / 50, z / 50)

    note(page, 13, 19.5, 114, "Bones of steel", 5)
    note(page, 13, 26.5, 114, "The Empire State Building, New York, 1931", 2.5, heavy=True)
    note(page, 13, 31.2, 114, "Stone stops the rain. Steel carries the weight", 2.5, heavy=True)

    def name(where: complex, title: str, text: str, to: complex, start: complex) -> None:
        note(page, where.real, where.imag, 40, title, 3.5)
        note(page, where.real, where.imag + 5.4, 27, text, 2.5)
        page.segment(where + start, to, overshoot=0, shake=0.05)
        page.arc(to, 0.35, shake=0.01)

    name(13 + 43j, "Mast", "meant for airships", at(-4, -5, 352), 13.5 - 1j)
    name(13 + 69j, "Stone", "a coat hung on the steel", at(-22, -17.6, height(75)), 17 - 1.6j)
    name(13 + 98j, "Steel", f"{STEEL_TONNES:,} tonnes of it".replace(",", " "), at(9, -20.6, height(51)), 15.5 - 1.6j)
    name(13 + 129j, "Steps", "let light into the street", at(-38, -23, height(30) - 1), 15.5 - 1.6j)

    note(page, 13, 186, 20, "Rock", 3.5)
    page.segment(27.6 + 183.4j, at(-52, -28.6, ROCK - 4), overshoot=0, shake=0.05)
    page.arc(at(-52, -28.6, ROCK - 4), 0.35, shake=0.01)

    note(page, 86, 40, 41, "Stiff joints", 3.5)
    page.model(joint(), View((3.2, -6.5, 3.4), (0, 0, 0), 6.0, (106, 57)), (84, 43, 127, 75), detail=0.8, resolution=11)
    note(page, 86, 77, 41, "Riveted top and bottom, a beam can't turn.", 2.5)
    seen = at(28.5, -2.93, height(57))  # where the joint is, on the frame
    page.arc(seen, 1.6, shake=0.02, twice=1.0)
    page.segment(seen + 1.6 * np.exp(-0.95j), 93 + 55j, overshoot=0, shake=0.05)

    note(page, 86, 98, 41, "Stiff frame", 3.5)
    sway_figure(page, 93 + 124.5j, 8, 7.2, 1.7, False)
    sway_figure(page, 115 + 124.5j, 8, 7.2, 0.6, True)
    note(page, 86, 131, 41, "Loose joints fold in the wind. Stiff ones bend and spring back.", 2.5)

    note(page, 86, 152, 41, "Elevators", 3.5)
    lift_figure(page, 93.5 + 189j, 0.105)
    note(page, 102, 160, 25, "Shafts stop where the walls step in, so desks stay near windows.", 2.5)

    note(page, 13, 197.5, 114, f"{TONNES:,} tonnes / {COLUMNS} columns = {tonnes_on_each_column():,} tonnes each".replace(",", " "), 2.5)
    note(page, 13, 202.6, 114, f"That is why they stand on rock, {-ROCK:.0f} m down", 2.5)
    return page


if __name__ == "__main__":
    file = Path(__file__).parent / "empire.svg"
    save(empire_state(), file)
    print(file)
