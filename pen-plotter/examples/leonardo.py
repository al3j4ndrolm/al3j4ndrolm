"""Two notebook pages in the manner of Leonardo da Vinci: a geared hoist and a flying screw.

    python examples/leonardo.py
    penplot svg examples/hoist.svg --scale 1 -c neptune4pro.toml -o hoist.gcode
"""

from __future__ import annotations

import cmath
import math
import sys
from pathlib import Path

import numpy as np

from penplot.text import layout_text
from sketch import Drawing, Model, View, bearing, gear_outline, vec

WIDTH, HEIGHT, MARGIN = 139.7, 215.9, 12.0  # half-letter, in mm


def note(page: Drawing, x: float, y: float, width: float, text: str, size: float = 2.5, style: str = "hand",
         align: str = "left", seed: int = 1, mirror: bool = False) -> None:
    """Handwriting with its first line at about y."""
    strokes = layout_text(text, width, 200, size=size, line_height=size * 1.75, style=style, align=align,
                          natural=0.6, seed=seed)[0]
    for s in strokes:
        s = complex(width, 0) - np.conj(s) if mirror else s
        page.strokes.append(s + complex(x, y - 1.7 * size))


def hoist_model() -> Model:
    m = Model()
    front, back = -0.9, 0.9
    # The frame.
    for y in (front, back):
        m.box((-0.1, y, 0.0), (4.0, 0.26, 0.26))
        m.box((0, y, 2.2), (4.2, 0.24, 0.24), x=(0, 0, 1), z=(1, 0, 0))
        m.box((1.36, y, 0.95), (1.65, 0.24, 0.24), x=(0, 0, 1), z=(1, 0, 0))
        for side in (-1, 1):
            foot, top = vec(side * 1.25 - 0.1 * (side < 0), y, 0.12), vec(side * 0.08, y, 1.5)
            if side < 0:
                m.box((foot + top) / 2, (np.linalg.norm(top - foot), 0.15, 0.17), x=top - foot, z=(0, 1, 0))
    for x in (-1.85, 1.7):
        m.box((x, 0, 0.0), (1.54, 0.24, 0.24), x=(0, 1, 0))
    m.box((0, 0, 3.15), (1.54, 0.2, 0.22), x=(0, 1, 0))
    m.box((0, 0, 4.2), (2.3, 0.26, 0.24), x=(0, 1, 0))
    # The jib, two beams with the pulleys between them.
    for y in (-0.2, 0.2):
        m.box((-0.85, y, 4.44), (3.5, 0.14, 0.24))
        a, b = vec(-0.1, y, 3.25), vec(-1.45, y, 4.33)
        m.box((a + b) / 2, (np.linalg.norm(b - a), 0.13, 0.15), x=b - a, z=(0, 1, 0))
    pulley = np.array([(t, 0.27) for t in np.linspace(0, 2 * np.pi, 41)])
    for x in (-0.12, -2.25):
        m.wheel((x, 0, 4.44), (0, 1, 0), pulley, 0.16, 0.05)
        m.cylinder((x, -0.36, 4.44), (x, 0.36, 4.44), 0.06, shade=0.7, steps=16)

    # The great wheel of 40 teeth, its spokes and the drum.
    axle, plane = 2.0, -1.28
    down = math.radians(-20)  # the direction from the wheel to the pinion
    contact = bearing((0, 1, 0), vec(math.cos(down), 0, math.sin(down)))
    outline = gear_outline(40, 1.16)
    outline[:, 0] += contact - math.pi / 40  # a tooth of the wheel on the line of centres
    m.wheel((0, plane, axle), (0, 1, 0), outline, 0.2, 0.86)
    m.cylinder((0, plane - 0.17, axle), (0, plane + 0.17, axle), 0.26, hole=0.11)
    for i in range(6):
        a = math.radians(60 * i + 12)
        d = vec(math.cos(a), 0, math.sin(a))
        m.box(vec(0, plane, axle) + 0.545 * d, (0.62, 0.13, 0.17), x=d, z=(0, 1, 0))
    m.cylinder((0, plane - 0.32, axle), (0, 1.2, axle), 0.11, shade=0.7, steps=20)
    m.cylinder((0, -0.62, axle), (0, 0.62, axle), 0.33)
    for y in (-0.66, 0.62):
        m.cylinder((0, y - 0.03, axle), (0, y + 0.05, axle), 0.5)

    # The pinion of 10 teeth and its crank.
    px, pz = 1.45 * math.cos(down), axle + 1.45 * math.sin(down)
    small = gear_outline(10, 0.29)
    small[:, 0] += contact + math.pi  # and a gap of the pinion
    m.wheel((px, plane, pz), (0, 1, 0), small, 0.3, 0.08)
    m.cylinder((px, -1.95, pz), (px, 1.15, pz), 0.08, shade=0.7, steps=18)
    arm = vec(math.cos(math.radians(-62)), 0, math.sin(math.radians(-62)))
    m.box(vec(px, -1.9, pz) + 0.36 * arm, (0.95, 0.1, 0.17), x=arm, z=(0, 1, 0))
    grip = vec(px, -1.9, pz) + 0.75 * arm
    m.cylinder(grip, grip + vec(0, -0.55, 0), 0.075, end_radius=0.09, steps=18)

    # The rope: round the drum, over both pulleys and down to the stone.
    r, thick = 0.33 + 0.045, 0.045
    t = np.linspace(0, 2 * math.pi * 9.5, 500)
    y = 0.45 - 0.5 * t / t[-1]
    m.tube(np.stack([r * np.cos(t), y, axle + r * np.sin(t)], -1), thick, twist=0.16)
    top, reach = 4.44, 0.29
    q = np.linspace(0, math.pi / 2, 14)
    path = [vec(-r - 0.01, y[-1], axle), vec(-0.41, 0, top)]
    path += [vec(-0.12 - reach * math.cos(k), 0, top + reach * math.sin(k)) for k in q]
    path += [vec(-2.25 - reach * math.sin(k), 0, top + reach * math.cos(k)) for k in q]
    path += [vec(-2.54, 0, 2.35)]
    path = np.array(path)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    even = np.linspace(0, s[-1], 260)
    m.tube(np.stack([np.interp(even, s, path[:, i]) for i in range(3)], -1), thick, twist=0.16)

    # The stone, slung in rope from an iron ring.
    c = vec(-2.54, 0, 1.25)
    m.ring((c[0], 0, 2.24), (0, 1, 0), 0.12, 0.035, shade=0.6)
    m.box(c, (0.95, 0.85, 0.8), shade=0.85, grain=False)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.tube(np.linspace(vec(c[0], 0, 2.12), c + vec(sx * 0.3, sy * 0.44, 0.42), 30), 0.03, twist=0.12)
            m.tube(np.linspace(c + vec(sx * 0.3, sy * 0.45, 0.42), c + vec(sx * 0.3, sy * 0.45, -0.42), 30), 0.03, twist=0.12)
        m.tube(np.linspace(c + vec(sx * 0.3, -0.45, 0.43), c + vec(sx * 0.3, 0.45, 0.43), 30), 0.03, twist=0.12)
    return m


def label(page: Drawing, text: str, at: complex, to: complex) -> None:
    """A letter with a thin line to what it names."""
    side = 1 if to.real > at.real else -1
    page.segment(at + complex(side * 1.8, 0), to, overshoot=0, shake=0.06)
    note(page, at.real - 1.2, at.imag + 1.2, 8, text, size=3.2, seed=ord(text[0]))


def spot(view: View, *point: float) -> complex:
    x, y, _ = view.project(vec(*point))
    return complex(x, y)


def polar(center: complex, radius: float, angle: float) -> complex:
    return center + radius * cmath.exp(-1j * angle)


def mesh_figure(page: Drawing, contact: complex) -> None:
    """How the teeth of wheel and pinion meet, with the circles that set them out."""
    big, small = 32.0, 8.0
    c1, c2 = contact - big, contact + small
    wheel, pinion = gear_outline(40, big), gear_outline(10, small)
    wheel[:, 0] -= math.pi / 40
    pinion[:, 0] += math.pi

    span = 0.50
    turns = (wheel[:, 0] + math.pi) % (2 * math.pi) - math.pi
    order = np.argsort(turns, kind="stable")
    keep = order[np.abs(turns[order]) < span]
    tooth_line = np.array([polar(c1, wheel[i, 1], turns[i]) for i in keep])
    page.line(tooth_line, shake=0.06, twice=1.0)
    page.line(np.array([polar(c2, r, a) for a, r in pinion]), shake=0.06, twice=1.0)
    page.arc(c1, big - 7.5, -span, span, shake=0.1)
    for sign in (-1, 1):  # the broken edge of the wheel
        a = sign * span
        page.line(np.array([polar(c1, big - 7.5 + k, a + 0.02 * (-1) ** k * (0 < k < 5)) for k in range(6)]), shake=0.12)
    page.arc(c2, 1.5, shake=0.05)

    edge = tooth_line - c1
    angle, radius = -np.angle(edge), np.abs(edge)
    order = np.argsort(angle)

    def in_wheel(x: float, y: float) -> bool:
        p = complex(x, y) - c1
        a, r = -cmath.phase(p), abs(p)
        return abs(a) < span - 0.02 and big - 7.2 < r < np.interp(a, angle[order], radius[order]) - 0.3

    def in_pinion(x: float, y: float) -> bool:
        p = complex(x, y) - c2
        a = (-cmath.phase(p) - pinion[0, 0]) % (2 * math.pi) + pinion[0, 0]
        return 1.9 < abs(p) < np.interp(a, pinion[:, 0], pinion[:, 1]) - 0.3

    page.hatch(in_wheel, (contact.real - 9, contact.imag - 17, contact.real + 4, contact.imag + 17), 0.85)
    page.hatch(in_pinion, (c2.real - 10, c2.imag - 10, c2.real + 10, c2.imag + 10), 0.85, angle=-48)
    # The two pitch circles, which roll on each other, and the line of centres.
    for c, r, limit in ((c1, big, 0.62), (c2, small, math.pi)):
        n = int(2 * limit * r / 2.2)
        for k in range(n):
            a0 = math.pi * (c is c2) - limit + 2 * limit * k / n
            page.arc(c, r, a0, a0 + 1.2 / r, shake=0.02)
    page.dashes(contact - 13, contact + 19)


def force_figure(page: Drawing, axle: complex) -> None:
    """The crank, gears and drum as levers."""
    drum, wheel, pinion, crank = 4.0, 12.4, 3.1, 8.0
    page.arc(axle, wheel, twice=1.0)
    page.arc(axle, drum, twice=1.0)
    page.arc(axle, 0.7)
    page.hatch(lambda x, y: 0.9 < abs(complex(x, y) - axle) < drum - 0.2, (axle.real - 5, axle.imag - 5, axle.real + 5, axle.imag + 5), 0.8)
    hub = axle + wheel + pinion
    page.arc(hub, pinion, twice=1.0)
    page.arc(hub, 0.6)
    grip = hub + crank * cmath.exp(1j * math.radians(35))
    page.segment(hub, grip, twice=1.0)
    page.arc(grip, 0.8)
    page.arrow(grip + 0.9j, grip + 9j)
    note(page, grip.real + 1.4, grip.imag + 8, 8, "F", 3)
    # Pushing the crank down turns the pinion right and the wheel left, which winds up this side.
    cord = axle + drum
    page.segment(cord, cord + 18j, overshoot=0, twice=1.0)
    page.line(cord + np.array([-3 + 18j, 3 + 18j, 3 + 23j, -3 + 23j, -3 + 18j]), twice=1.0, shake=0.06)
    page.hatch(lambda x, y: abs(x - cord.real) < 2.8 and 18.2 < y - cord.imag < 22.8,
               (cord.real - 3, cord.imag + 18, cord.real + 3, cord.imag + 23), 0.7)
    note(page, cord.real - 8.5, cord.imag + 22, 8, "W", 3)


def joint_model() -> Model:
    """A mortise and tenon, pulled apart to show the inside."""
    m = Model()
    m.box((0, 0, 2.05), (1.7, 0.8, 0.8), x=(0, 0, 1), z=(1, 0, 0))
    m.box((0, 0, 0.95), (0.55, 0.3, 0.8), x=(0, 0, 1), z=(1, 0, 0))
    m.cylinder((0, -0.95, 0.95), (0, -0.55, 0.95), 0.07, steps=14)
    for x, long in ((-0.95, 1.1), (0.95, 1.1)):
        m.box((x, 0, -0.3), (long, 0.8, 0.8))
    for y in (-0.275, 0.275):
        m.box((0, y, -0.3), (0.8, 0.25, 0.8), grain=False)
    m.cylinder((0, -0.42, -0.25), (0, -0.40, -0.25), 0.08, shade=0.2, steps=14)
    return m


def hoist() -> Drawing:
    page = Drawing(seed=5)
    view = View((4.6, -11.2, 5.0), (-0.45, 0, 2.15), 19.0, (66, 83))
    page.model(hoist_model(), view, (12.5, 25, 127, 143), ground=-0.13)

    note(page, 13, 19, 114, "Of the hoist with toothed wheels", 4.4, seed=3)
    note(page, 95, 49, 31, "The man turns the crank C, and the little wheel B of ten teeth drives the great wheel A of forty. "
         "So B must turn four times that A may turn once.", 2.3, seed=8)
    note(page, 13, 25.5, 114, "What is gained in strength is lost in speed", 2.3, seed=41, mirror=True)
    note(page, 13, 60, 18, "Let the cord be new, and wound close, so it does not ride upon itself.", 2.2, seed=12)
    label(page, "A", complex(36, 109), spot(view, -0.86, -1.38, 1.45))
    label(page, "B", complex(99, 87), spot(view, 1.42, -1.43, 1.76))
    label(page, "C", complex(78, 141), spot(view, 1.68, -2.45, 0.78))
    label(page, "D", complex(102, 78), spot(view, 0.35, 0.68, 2.3))
    label(page, "E", complex(16, 101), spot(view, -2.95, -0.43, 1.2))

    mesh_figure(page, complex(31, 163))
    note(page, 13, 186, 39, "The teeth meet upon the line of centres, where the two circles roll without slipping.", 2.2, seed=21)

    force_figure(page, complex(68, 158))
    note(page, 57, 191, 40, "Crank to drum is 2 to 1, wheel to pinion 4 to 1.", 2.2, seed=22)
    note(page, 57, 201, 40, "W = 2 x 4 x F = 8 F", 2.7, seed=23)

    detail = View((3.2, -6.5, 3.4), (0, 0, 1.0), 9.5, (112, 163))
    page.model(joint_model(), detail, (97, 142, 127, 185), detail=0.8, resolution=10)
    note(page, 99, 191, 28, "The post is let into the beam and pinned with oak.", 2.2, seed=25)
    return page


def sail(turns: float = 2.0, ribs: int = 11, rows: int = 260, columns: int = 30):
    """The linen screw: a spiral that narrows as it climbs, sagging between its ribs."""
    t = np.linspace(0, 1, rows)[:, None]
    angle = t * turns * 2 * np.pi + 0.55
    between = np.abs(np.sin(angle * ribs / 2))
    radius = 2.15 - 0.95 * t ** 1.1 - 0.07 * between
    s = np.linspace(0.05, 1, columns)[None, :]
    height = 1.45 + 2.55 * t - 0.13 * between * s**1.5 + 0.16 * (1 - s) ** 2
    reach = radius * s
    return np.stack([reach * np.cos(angle), reach * np.sin(angle), np.broadcast_to(height, reach.shape)], -1), angle[:, 0]


def screw_model() -> Model:
    m = Model()
    cloth, angle = sail()
    m.surface(cloth, shade=0.84, contour="rows", contour_gap=0.8)
    for _ in range(46):  # folds, gathered at the mast
        i, inner = m.rng.randrange(len(cloth)), m.rng.randrange(1, 4)
        m.edges.append(cloth[i, inner : inner + m.rng.randrange(5, 14)] + vec(0, 0, 0.004))
    m.tube(cloth[:, -1], 0.032, shade=0.8)
    first = math.ceil(angle[0] * 11 / 2 / math.pi)
    for k in range(first, int(angle[-1] * 11 / 2 / math.pi) + 1):
        i = int(np.argmin(np.abs(angle - k * 2 * math.pi / 11)))
        m.tube(cloth[i] + vec(0, 0, -0.02), 0.02, shade=0.8)
        m.tube(cloth[i] + vec(0, 0, 0.02), 0.012, shade=0.8)
    for i in (0, -1):
        m.tube(cloth[i], 0.035, shade=0.8)

    m.cylinder((0, 0, 0.1), (0, 0, 4.6), 0.115, end_radius=0.075, steps=24)
    for z in (0.62, 1.32, 4.12):
        m.cylinder((0, 0, z), (0, 0, z + 0.1), 0.16, shade=0.6, steps=24)
    # The platform, its planks, and the stays that hold the mast.
    m.cylinder((0, 0, -0.08), (0, 0, 0.1), 1.75, shade=1.0, steps=96, contour_gap=1.0)
    m.cylinder((0, 0, 0.1), (0, 0, 0.17), 0.45, steps=40)
    for y in np.arange(-1.5, 1.6, 0.3):
        half = math.sqrt(1.75**2 - y * y) - 0.02
        m.edges.append(np.linspace(vec(-half, y, 0.102), vec(half, y, 0.102), 60))
        m._grain(vec(0, y + 0.15, 0.103), vec(half * 0.9, 0, 0), vec(0, 0.13, 0), 2 * half)
    for k in range(8):
        a = math.radians(45 * k + 18)
        m.tube(np.linspace(vec(1.55 * math.cos(a), 1.55 * math.sin(a), 0.1), vec(0.1 * math.cos(a), 0.1 * math.sin(a), 1.36), 24), 0.035)
    # Bars for the men to push.
    for k in range(4):
        a = math.radians(90 * k + 38)
        d = vec(math.cos(a), math.sin(a), 0)
        m.cylinder(d * 0.1 + vec(0, 0, 0.67), d * 1.35 + vec(0, 0, 0.67), 0.05, end_radius=0.04, steps=14)
    return m


def lashing_model() -> Model:
    """A rib tied to the hoop, with the linen turned over it."""
    m = Model()
    t = np.linspace(-0.75, 0.75, 50)
    hoop = np.stack([2.4 * np.sin(t), 2.4 * np.cos(t) - 2.4, np.zeros(50)], -1)
    m.tube(hoop, 0.2, contour=True)
    m.cylinder((0, -2.3, 0.33), (0, 0.55, 0.33), 0.15, steps=24)
    for dy in np.linspace(-0.17, 0.17, 5):
        a = np.linspace(0, 2 * np.pi, 40)
        m.tube(np.stack([0.25 * np.cos(a), np.full(40, dy) + 0.05 * np.sin(a), 0.14 + 0.4 * np.sin(a)], -1), 0.045, shade=0.8)
    return m


def spiral_figure(page: Drawing, c: complex) -> None:
    """The sail seen from above, set out with compass and rule."""
    outer = 16.0
    page.arc(c, outer, shake=0.05)
    page.arc(c, outer * 1.2 / 2.15, shake=0.05)
    page.arc(c, 0.9)
    for k in range(11):
        page.segment(polar(c, 0.9, k * 2 * math.pi / 11), polar(c, outer + 1.2, k * 2 * math.pi / 11), overshoot=0.4, shake=0.05)
    t = np.linspace(0, 1, 160)
    r = outer * (2.15 - 0.95 * t) / 2.15
    page.line(np.array([polar(c, rr, a) for rr, a in zip(r, 2 * 2 * np.pi * t)]), twice=1.0, shake=0.08)
    page.dashes(c - outer - 4, c + outer + 4)
    page.dashes(c - 1j * (outer + 4), c + 1j * (outer + 4))
    page.hatch(lambda x, y: _in_sail(complex(x, y) - c, outer), (c.real - 17, c.imag - 17, c.real + 17, c.imag + 17), 0.9)


def _in_sail(p: complex, outer: float) -> bool:
    """The part of the plan where one turn of the sail lies over another."""
    turn = (-cmath.phase(p)) % (2 * math.pi) / (2 * math.pi)
    return 1.2 < abs(p) < outer * (2.15 - 0.95 * (turn + 1) / 2) / 2.15


def screw() -> Drawing:
    page = Drawing(seed=9)
    view = View((2.6, -11.5, 6.4), (0, 0, 2.1), 20.5, (67, 86))
    page.model(screw_model(), view, (12.5, 25, 127, 147), light=(-1.0, -0.55, 1.5), ground=-0.09)

    note(page, 13, 19, 114, "Of the screw that would climb the air", 4.4, seed=4)
    note(page, 13, 25.5, 114, "Who would fly must first learn the ways of the wind", 2.3, seed=42, mirror=True)
    note(page, 13, 38, 30, "As a screw of iron bores into wood, so a broad screw of linen, turned with great speed, should bore into the air and rise.", 2.3, seed=31)
    note(page, 98, 42, 29, "Stop the pores of the linen with starch, that no wind may pass.", 2.3, seed=32)
    rim = sail()[0][90:170, -1]
    label(page, "A", complex(118, 70), spot(view, *rim[np.argmax(view.project(rim)[0])]))
    label(page, "B", complex(20, 99), spot(view, -0.16, 0, 1.37))
    label(page, "C", complex(20, 112), spot(view, -0.95, -0.72, 0.68))

    spiral_figure(page, complex(34, 169))
    note(page, 13, 194.5, 42, "The sail from above. Where I hatch, one turn lies over the other.", 2.2, seed=33)

    detail = View((2.6, -5.2, 3.6), (0, -0.55, 0.1), 11.5, (78, 167))
    page.model(lashing_model(), detail, (57, 150, 100, 187), detail=0.8, resolution=10)
    note(page, 60, 194, 38, "Each rib is bound to the hoop with waxed cord.", 2.2, seed=34)

    note(page, 102, 157, 26, "But the air pushes back: as the sail turns one way, the floor and the men on it turn the other. So it needs a second screw, turning against the first.", 2.2, seed=35)
    return page


def save(page: Drawing, path: Path) -> None:
    points = np.concatenate(page.strokes)
    out = (points.real < MARGIN) | (points.real > WIDTH - MARGIN) | (points.imag < MARGIN) | (points.imag > HEIGHT - MARGIN)
    if out.any():
        raise ValueError(f"{path.name} goes into the margin near {points[out][0]:.1f}")
    lines = "\n".join('<polyline points="' + " ".join(f"{p.real:.2f},{p.imag:.2f}" for p in s) + '"/>' for s in page.strokes)
    path.write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}mm" height="{HEIGHT}mm" viewBox="0 0 {WIDTH} {HEIGHT}" '
        f'fill="none" stroke="#4a2f1b" stroke-width="0.25" stroke-linecap="round" stroke-linejoin="round">\n{lines}\n</svg>\n',
        encoding="utf-8",
    )


PAGES = {"hoist": hoist, "screw": screw}

if __name__ == "__main__":
    for name in sys.argv[1:] or PAGES:
        file = Path(__file__).parent / f"{name}.svg"
        save(PAGES[name](), file)
        print(file)
