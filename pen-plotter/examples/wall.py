"""A notebook page on how the Great Wall was built, from the Ming wall near Beijing.

Sizes are in metres. The wall follows a line over the hills: `s` runs along it, `d` across it to the
right, and z is up. The outer side, where an enemy would come from, is on the left.

    python examples/wall.py
    penplot svg examples/wall.svg --scale 1 -c neptune4pro.toml -o wall.gcode
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from scipy.interpolate import CubicSpline

from notebook import dimension, name, note, save, spot
from sketch import Drawing, View, vec
from ship import Yard

# A usual size for the wall near Beijing. It changes from place to place, and so do the sources.
FOOT, ROAD, HIGH = 6.5, 5.8, 7.8
SKIN, STONE = 0.8, 1.7  # how thick the brick is, and how high the stone blocks at the foot
TOTAL_KM = 21_196  # every wall of every dynasty, in the survey of 2012
EARTH_KM = 40_075  # round the equator

UNIT = 10  # metres to the drawing engine's unit
LINE = np.array([(0, 0, 0), (10, 24, 3), (27, 45, 9), (47, 66, 14), (58, 95, 21), (46, 128, 31), (18, 152, 41), (-14, 178, 46), (-60, 200, 40)], float)
_s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(LINE[:, :2], axis=0), axis=1))])
_path = CubicSpline(_s, LINE)
LENGTH = _s[-1]
TOWERS = (_s[3], _s[6])


def on_wall(s: float, d: float, z: float) -> np.ndarray:
    """A point `d` to the right of the middle of the wall, `z` above its foot."""
    p, t = _path(s), _path(s, 1)
    across = np.array([t[1], -t[0]]) / math.hypot(t[0], t[1])
    return vec(p[0] + d * across[0], p[1] + d * across[1], p[2] + z)


def heading(s: float) -> np.ndarray:
    t = _path(s, 1)
    return vec(t[0], t[1], 0) / math.hypot(t[0], t[1])


def strip(yard: Yard, places, start: float, stop: float, step: float = 1.5, **look) -> np.ndarray:
    """A surface along the wall through these (d, z) places."""
    grid = np.array([[on_wall(s, *place) for place in places] for s in np.linspace(start, stop, max(3, round((stop - start) / step)))])
    yard.sheet(grid, **look)
    return grid


def block(yard: Yard, s: float, d: float, z: float, long: float, wide: float, high: float, shade: float = 1.0) -> None:
    """A box that lies along the wall, with its foot at z."""
    k = yard.k
    yard.model.box(on_wall(s, d, z + high / 2) * k, np.array([long, wide, high]) * k, x=heading(s), shade=shade, grain=False)


def wall(yard: Yard) -> None:
    f, r = FOOT / 2, ROAD / 2
    left = strip(yard, [(-f, 0), (-r, HIGH)], 0, LENGTH, shade=0.95)
    strip(yard, [(f, 0), (r, HIGH)], 0, LENGTH, shade=1.0)
    strip(yard, [(-r, HIGH), (r, HIGH)], 0, LENGTH, shade=1.6)
    yard.edge(left[:, 1])
    yard.edge([on_wall(s, r - 0.42, HIGH + 0.03) for s in np.linspace(0, TOWERS[0] - 4.5, 60)])
    for side in (-1, 1):  # the top of the stone
        d = side * (f + (r - f) * STONE / HIGH + 0.05)
        yard.edge([on_wall(s, d, STONE) for s in np.linspace(0, TOWERS[0] - 4.5, 60)])
    clear = [(t - 13, t + 14) for t in TOWERS]

    # The battlement on the outer side, and a plain low wall on the inner one.
    s = 1.0
    while s < LENGTH - 4:
        if not any(a < s < b for a, b in clear):
            block(yard, s, -r + 0.25, HIGH, 1.7, 0.45, 1.8, 1.3)
        s += 2.5 if s < 18 else 7 if s < TOWERS[0] + 45 else 5  # fewer where they would run together
    low = strip(yard, [(r - 0.4, HIGH), (r - 0.4, HIGH + 1)], 0, LENGTH, shade=2.5)
    strip(yard, [(r - 0.4, HIGH + 1), (r, HIGH + 1)], 0, LENGTH, shade=1.6)
    yard.edge(low[:, 1])
    yard.edge([on_wall(0, r - 0.4, HIGH), on_wall(0, r - 0.4, HIGH + 1), on_wall(0, r, HIGH + 1), on_wall(0, r, HIGH)])
    for s in np.arange(6, 60, 1.5):  # steps
        yard.edge([on_wall(s, -r + 0.5, HIGH + 0.03), on_wall(s, r - 0.4, HIGH + 0.03)])


def tower(yard: Yard, s: float, near: bool) -> None:
    long, wide, top = 9.0, 8.6, HIGH + 5.5
    block(yard, s, 0, -4, long, wide, top + 4, 1.1)
    middle, along, across = on_wall(s, 0, 0), heading(s), on_wall(s, 1, 0) - on_wall(s, 0, 0)
    yard.edge([on_wall(s - long / 2 - 0.05, d, 0.1 - fall(s, d)) for d in np.linspace(FOOT / 2, wide / 2, 4)])
    d = -wide / 2 - 0.05
    yard.edge([on_wall(s + a, d, 0.1 - fall(s + a, d)) for a in np.linspace(-long / 2, long / 2, 9)])
    # The battlement on the flat roof, only on the side that shows, or the rows would run together.
    for n in range(4 if near else 3):
        if near:
            a, b, size = -long / 2 + 0.25, -wide / 2 + 0.7 + n * (wide - 1.4) / 3, (0.45, 1.4, 1.5)
        else:
            a, b, size = -long / 2 + 0.7 + n * (long - 1.4) / 2, -wide / 2 + 0.25, (1.4, 0.45, 1.5)
        yard.model.box((middle + a * along + b * across + vec(0, 0, top + 0.75)) * yard.k, np.array(size) * yard.k, x=along, shade=1.3, grain=False)

    def opening(place, low: float, wide: float, high: float) -> None:
        """An arch, on a face of the tower. `place` turns a distance along the face into a point."""
        t = np.linspace(0, np.pi, 11)
        x = np.concatenate([[-wide / 2], -wide / 2 * np.cos(t), [wide / 2, -wide / 2]])
        z = np.concatenate([[low], low + high + wide / 2 * np.sin(t), [low, low]])
        yard.edge([place(a, b) for a, b in zip(x, z)])

    outer = lambda at: lambda a, z: middle - across * (wide / 2 + 0.06) + along * (at + a) + vec(0, 0, z)
    front = lambda at: lambda a, z: middle - along * (long / 2 + 0.06) + across * (at + a) + vec(0, 0, z)
    for at in (-2.6, 0, 2.6):
        opening(outer(at), HIGH + 2.2, 1.0, 1.1)
    if near:
        opening(front(0), HIGH, 1.3, 2.0)
        for at in (-2.7, 2.7):
            opening(front(at), HIGH + 2.2, 1.0, 1.1)


def fall(s: float, d: float) -> float:
    """How far the hill has dropped, `d` to the side of the wall."""
    away = max(abs(d) - FOOT / 2, 0)
    return 0.028 * away**1.75 * (1 + 0.25 * math.sin(s / 11 + (d > 0) * 2)) + 0.5 * math.sin(s / 5 + d / 3) * min(away / 8, 1)


def hill(yard: Yard) -> None:
    """The ridge under the wall, with short strokes that run down its sides, and mountains behind."""
    rows = np.linspace(0, LENGTH, 120)
    rng = np.random.default_rng(7)
    for side in (-1, 1):
        across = side * np.linspace(FOOT / 2 - 0.2, 26, 16)
        yard.sheet([[on_wall(s, d, -fall(s, d)) for d in across] for s in rows], shade=6)
        for a, b in ((0, TOWERS[0] - 4.5), (TOWERS[0] + 4.5, TOWERS[1] - 4.5), (TOWERS[1] + 4.5, LENGTH)):
            yard.edge([on_wall(s, side * (FOOT / 2 + 0.05), 0.05) for s in np.linspace(a, b, 70)])
        s = 6.0
        while s < 150:
            start = rng.uniform(5, 18 if side > 0 else 12)
            run = side * np.linspace(start, start + rng.uniform(2, 6), 8)
            yard.edge([on_wall(s + 0.12 * k, d, -fall(s, d) + 0.05) for k, d in enumerate(run)])
            s += rng.uniform(1.5, 4)
        yard.edge([on_wall(0, d, -fall(0, d)) for d in side * np.linspace(FOOT / 2, 13 if side < 0 else 3.4, 14)])  # the cut, on the ground
    x = np.linspace(-420, 420, 160)
    for far, high, seed in ((420, 98, 0.0), (620, 148, 2.0)):
        z = high + 22 * np.sin(x / 71 + seed) + 11 * np.sin(x / 29 + 2 * seed) + 4 * np.sin(x / 11)
        ridge = np.column_stack([x + 130, np.full(len(x), far), z])
        yard.edge(ridge)
        ridge = ridge - vec(0, 0.5, 0)
        yard.sheet(np.stack([ridge, ridge * vec(1, 1, 0)]), np.broadcast_to(vec(0, -1, 0), (2, len(x), 3)), shade=4, part=1)  # no shadow of the wall on them


def inside(yard: Yard) -> None:
    """The near end, cut square: brick outside, stone at the foot, and earth and rubble in the middle."""
    f, r = FOOT / 2, ROAD / 2
    out = -0.04 * heading(0)

    def edge_of(z: float) -> float:
        return f + (r - f) * z / HIGH

    def draw(*places) -> None:
        yard.edge([on_wall(0, d, z) + out for d, z in places])

    face = np.array([[on_wall(0, -edge_of(z), z), on_wall(0, edge_of(z), z)] for z in (0, HIGH)])
    yard.sheet(face, np.broadcast_to(-heading(0), face.shape), shade=2)
    draw((-f, 0), (-r, HIGH), (r, HIGH), (f, 0), (-f, 0))
    for side in (-1, 1):
        draw((side * (edge_of(0) - 1.3), 0), (side * (edge_of(STONE) - 1.3), STONE), (side * edge_of(STONE), STONE))
        draw((side * (edge_of(STONE / 2) - 1.3), STONE / 2), (side * edge_of(STONE / 2), STONE / 2))
        draw((side * (edge_of(STONE) - SKIN), STONE), (side * (r - SKIN), HIGH - 0.6))
        for z in np.arange(STONE + 0.55, HIGH - 0.7, 0.55):
            draw((side * edge_of(z), z), (side * (edge_of(z) - SKIN), z))
    draw((-r + SKIN, HIGH - 0.6), (r - SKIN, HIGH - 0.6))
    for z in (2.7, 3.9, 5.1, 6.3):  # layers of rammed earth
        for a, b in ((-0.95, -0.35), (-0.2, 0.3), (0.45, 0.95)):
            w = edge_of(z) - SKIN
            draw((a * w, z), (b * w, z + 0.05))
    rng = np.random.default_rng(4)
    for d, z, size in ((-1.4, 0.5, 0.42), (-0.4, 0.42, 0.36), (0.6, 0.5, 0.45), (1.5, 0.4, 0.3), (-1.0, 1.4, 0.4), (0.1, 1.3, 0.42), (1.1, 1.45, 0.38), (-1.9, 2.1, 0.25), (1.9, 2.1, 0.28)):
        t = np.linspace(0, 2 * np.pi, 7) + rng.uniform(0, 1)
        q = size * (1 + 0.18 * np.sin(3 * t + d * 5))
        draw(*zip(d + 1.2 * q * np.cos(t), z + 0.8 * q * np.sin(t)))


def shape_figure(page: Drawing, foot: complex, scale: float) -> None:
    """The wall cut across, with its sizes. `foot` is the middle of its foot."""
    f, r = scale * FOOT / 2, scale * ROAD / 2
    top = foot - 1j * scale * HIGH
    page.line(np.array([foot - f, top - r, top + r, foot + f, foot - f]), shake=0.03, twice=1.0)
    page.line(np.array([top - r, top - r - 1.8j * scale, top - r + 0.5 * scale - 1.8j * scale, top - r + 0.5 * scale]), shake=0.02)
    page.line(np.array([top + r, top + r - 1j * scale, top + r - 0.5 * scale - 1j * scale, top + r - 0.5 * scale]), shake=0.02)
    page.line(top + r + np.array([0, 2.3 + 0.35j, 2.3 + 0.8j, 0.1 + 0.8j]), shake=0.01, twice=1.0)  # where the rain runs out
    note(page, (top + r).real + 0.9, top.imag - 0.9, 16, "spout", 1.95, heavy=True)
    page.line(np.array([foot - f - 4, foot + f + 7]), shake=0.04)
    side = foot + f + 3
    dimension(page, side, side - 1j * scale * HIGH, f"{HIGH} m", side + 1.2 - 0.45j * scale * HIGH)
    dimension(page, foot - f + 2.2j, foot + f + 2.2j, f"{FOOT} m", foot + 5.6j - 3)
    dimension(page, top - r + 2j, top + r + 2j, f"{ROAD} m", top + 5.4j - 3)


def brick_figure(page: Drawing, corner: complex) -> None:
    """Bricks laid in mortar, so that no joint is above another. `corner` is the lower left one."""
    long, high, gap = 11.2, 4.6, 1.3
    for course in range(4):
        y = corner.imag - course * (high + gap)
        x = corner.real - (long + gap) / 2 * (course % 2)
        while x < corner.real + 33:
            a, b = max(x, corner.real), min(x + long, corner.real + 33)
            if b - a > 1:
                page.line(np.array([complex(a, y), complex(b, y), complex(b, y - high), complex(a, y - high), complex(a, y)]), shake=0.05)
            x += long + gap
    joint = corner + 18.1 - 1j * (4 * high + 3 * gap - 1.5)
    note(page, joint.real + 1.5, joint.imag - 3.9, 16, "mortar", 1.95, heavy=True)
    page.segment(joint + 0.9 - 3.6j, joint, overshoot=0, shake=0.02)
    page.arc(joint, 0.35, shake=0.01)


def signal_figure(page: Drawing, corner: complex) -> None:
    """Smoke on one hill, answered on the next. `corner` is the lower left of the figure."""
    x = np.linspace(0, 35, 80)
    hills = 7 * np.exp(-(((x - 9) / 7) ** 2)) + 13 * np.exp(-(((x - 29) / 6) ** 2)) + 1.5
    page.line(corner + x - 1j * hills, shake=0.04, twice=1.0)
    for middle, base, size, smokes in ((9, 8.4, 3.0, 3), (29, 14.4, 2.0, 3)):
        foot = corner + middle - 1j * base
        page.line(foot + size * np.array([-1, -0.85 - 2j, -1 - 2j, -1 - 2.4j, 1 - 2.4j, 1 - 2j, 0.85 - 2j, 1]), shake=0.02, twice=1.0)
        page.line(foot + size * np.array([-0.2, -0.2 - 0.8j, 0.2 - 0.8j, 0.2]), shake=0.01)
        for k in range(smokes):
            up = np.linspace(0, 1, 50)
            across = (k - (smokes - 1) / 2) * 0.75 * size
            sway = size * (0.55 * up * np.sin(9 * up + k) + 0.9 * up**1.5)
            page.line(foot + across + sway - 1j * size * (2.6 + 3.4 * up), shake=0.02)


def cubic_metres() -> int:
    """In one metre of wall, without its battlements."""
    return round((FOOT + ROAD) / 2 * HIGH)


def great_wall() -> Drawing:
    page = Drawing(seed=8)
    note(page, 13, 19.5, 114, "A wall that climbs", 5)
    note(page, 13, 26.5, 114, "The Great Wall of China, as the Ming dynasty built it", 2.5, heavy=True)
    note(page, 13, 31.2, 114, "Great things are built one brick at a time", 2.5, heavy=True)

    yard = Yard(UNIT)
    hill(yard)
    wall(yard)
    inside(yard)
    for number, s in enumerate(TOWERS):
        tower(yard, s, number == 0)
    view = View(vec(-30, -27, 25) / UNIT, vec(22, 40, 12) / UNIT, 9.6, (60, 74))
    page.model(yard.model, view, (13, 36, 93, 121), detail=0.85, resolution=10)

    def at(s: float, d: float, z: float) -> complex:
        return spot(view, *(on_wall(s, d, z) / UNIT))

    left = -1.5 - 1.6j
    name(page, 96 + 40j, "Tower", "lookout and shelter", at(TOWERS[0] - 4.5, 1.2, HIGH + 4.3), left, 31)
    name(page, 96 + 57.5j, "Road", "drains rain to the inner side", at(9.7, 1.2, HIGH), left, 31)
    name(page, 96 + 75j, "Brick", "a skin to keep rain out", at(0, 2.7, 5.0), left, 31)
    name(page, 96 + 92.5j, "Core", "rammed earth and rubble", at(0, 0.6, 3.4), left, 31)
    name(page, 96 + 110j, "Stone", "big blocks for the heavy foot", at(0, 2.6, 0.45), left, 31)
    name(page, 13 + 84j, "Battlement", "cover on the enemy side", at(6, -2.85, HIGH + 0.9), 33.5 - 1.6j, 34)

    for x, title, text in (
        (13, "Shape", "Sides that lean in hold back the heavy core. Sizes vary."),
        (53, "Sticky rice", "Rice soup in the lime made the mortar denser and stronger."),
        (93, "Signals", "Smoke by day, fire by night. Three, with three shots: over 1 000 men."),
    ):
        note(page, x, 128, 36, title, 3.5)
        note(page, x, 172, 35, text, 2.5)
    shape_figure(page, 26 + 161j, 3.0)
    brick_figure(page, 53.3 + 161j)
    signal_figure(page, 92.5 + 161j)

    note(page, 13, 197.5, 114, f"({FOOT} + {ROAD}) / 2 x {HIGH} = {cubic_metres()} cubic m in each metre", 2.5)
    note(page, 13, 202.6, 114, f"{TOTAL_KM // 1000} {TOTAL_KM % 1000} km, every dynasty: half way round the Earth", 2.5)
    return page


if __name__ == "__main__":
    file = Path(__file__).parent / "wall.svg"
    save(great_wall(), file)
    print(file)
