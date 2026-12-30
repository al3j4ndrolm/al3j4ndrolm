"""A notebook page on how to print these pages, from laying the paper on the bed to taking the pen out.

Sizes are in mm. x runs right along the gantry, y back and z up from the paper, as on the printer. The numbers
come from the same settings that write the G-code. The printer is simplified, with the mount from hardware/.

    python examples/printing.py
    penplot svg examples/printing.svg --scale 1 -c neptune4pro.toml -o printing.gcode
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np

from empire import BLOCKS, height
from notebook import note, save, spot
from penplot.config import Config, place_page
from sketch import Drawing, View, vec
from ship import Yard

CONFIG = Config.load(Path(__file__).parent.parent / "neptune4pro.toml")
PAGE = place_page(CONFIG)  # where the paper lies on the bed
BED = CONFIG.x_max - CONFIG.x_min  # the bed is square
DEEP, WIDE = PAGE.width, PAGE.height  # the paper lies sideways
AHEAD = -CONFIG.pen_offset_y  # how far the pen is in front of the nozzle
PEN = complex(*PAGE.to_bed(66.2, 118))  # the spot on the bed that the pen is drawing, on the wall of the little tower
MINUTES = 13


def on_bed(points: np.ndarray) -> np.ndarray:
    """Page coordinates to bed coordinates, both as complex numbers."""
    return np.array([complex(*PAGE.to_bed(p.real, p.imag)) for p in np.atleast_1d(points)])


def little_drawing() -> list[np.ndarray]:
    """A tower and some lines of text, as a page would have them, on the paper."""
    side, low = [], 0.0
    for floor, long, _ in BLOCKS:
        side += [complex(long / 2, -low), complex(long / 2, -height(floor))]
        low = height(floor)
    side = np.array([*side, -381j])
    tower = np.concatenate([side, -np.conj(side[::-1]), side[:1]]) * 0.36 + complex(56, 184)
    lines = [np.array([complex(14, y), complex(x, y)]) for y, x in ((20, 80), (29, 112))]
    lines += [np.array([complex(98, y), complex(125, y)]) for y in (62, 72, 112, 122, 162, 172)]
    return [tower, *lines]


def printer(yard: Yard) -> None:
    """The printer in the middle of a page. The nozzle is over y = 0, and the bed slides under it."""
    x, slide = PEN.real, -AHEAD - PEN.imag
    down = CONFIG.z_down

    yard.box((-52, -120, -62), (BED + 52, 165, -28), 1.4)
    yard.box((-5, slide - 5, -5), (BED + 5, slide + BED + 5, -0.6), 1.5)
    bed = [(p.real, p.imag + slide) for p in on_bed(np.array([0, DEEP, DEEP + 1j * WIDE, 1j * WIDE, 0]))]
    yard.edge([(*p, 0) for p in bed])
    for stroke in little_drawing()[:3]:  # the rest is hidden, or looks like scratches
        t = np.linspace(0, len(stroke) - 1, 12 * len(stroke))
        stroke = np.interp(t, range(len(stroke)), stroke.real) + 1j * np.interp(t, range(len(stroke)), stroke.imag)
        yard.edge([(p.real, p.imag + slide, 0.3) for p in on_bed(stroke)])

    for side in (-40, BED + 12):
        yard.box((side, 42, -28), (side + 28, 72, 292), 1.3)
    yard.box((-40, 42, 292), (BED + 40, 72, 312), 1.0)
    yard.box((-46, 24, 48), (BED + 46, 42, 74), 1.3)

    # The toolhead and, in front of it, the frame, its two springs and the clamp that holds the pen.
    yard.box((x - 33, -31, down + 9), (x + 33, 24, down + 98), 1.3)
    yard.rod((x, 0, down), (x, 0, down + 9), 1.0, 5.0, steps=16)
    base = down + 15
    for side in (-1, 1):
        yard.box((x + 34 * side - 3, -38, base + 28), (x + 34 * side + 3, 8, base + 44), 1.0)
        yard.box((x + 34 * side - 3, -38, base + 44), (x + 34 * side + 3, -32, base + 62), 1.0)
    yard.box((x - 91, -64, base + 62), (x + 44, -38, base + 88), 1.3)
    yard.box((x - 91, -64, base), (x - 80, -38, base + 62), 1.3)
    for z in (base + 1, base + 42):
        yard.box((x - 80, -64, z), (x - 18, -38, z + 1.2), 2.0)
    yard.box((x - 18, -64, base), (x + 18, -38, base + 45), 1.0)
    yard.box((x - 17, -72, base + 14), (x + 17, -64, base + 32), 1.0)
    yard.rod((x, -72, base + 23), (x, -84, base + 23), 8, 8, steps=20)
    yard.rod((x, -AHEAD, 0), (x, -AHEAD, 17), 0.6, 5, steps=20)
    yard.rod((x, -AHEAD, 17), (x, -AHEAD, 150), 5, 5, steps=20)


def dimension(page: Drawing, a: complex, b: complex, text: str, at: complex) -> None:
    """A length between two points, with its size in mm written at `at`."""
    page.segment(a, b, overshoot=0, shake=0.02)
    along = (b - a) / abs(b - a)
    for tip, way in ((a, along), (b, -along)):
        page.line(tip + 0.9 * way * np.array([np.exp(0.5j), 0, np.exp(-0.5j)]), shake=0.01)
    note(page, at.real, at.imag, 20, text, 1.95)


def plan(page: Drawing, corner: complex, scale: float) -> None:
    """The bed from above. `corner` is its front left corner on the page."""
    def at(p):
        return corner + scale * np.conj(p)

    page.line(at(np.array([0, BED, BED + 1j * BED, 1j * BED, 0])), shake=0.05, twice=1.0)
    page.line(at(on_bed(np.array([0, DEEP, DEEP + 1j * WIDE, 1j * WIDE, 0]))), shake=0.04, twice=1.0)
    for stroke in little_drawing():
        page.line(at(on_bed(stroke)), shake=0.02)
    for x in (24, BED - 24):  # tape
        for y in (PAGE.y, PAGE.y + DEEP):
            page.line(at(complex(x, y) + np.array([-11 - 8j, 11 - 8j, 11 + 8j, -11 + 8j, -11 - 8j])), shake=0.01)
    # How far back the pen can reach.
    page.dashes(at(1j * CONFIG.reach[3]), at(BED + 1j * CONFIG.reach[3]))
    note(page, at(8).real, at(1j * 196).imag, 36, "out of reach", 1.95)
    x = corner.real + scale * BED / 2
    edge = corner.imag - scale * PAGE.y
    dimension(page, complex(x, edge), complex(x, corner.imag), f"{PAGE.y:.0f} mm", complex(x - 4.2, edge - 1.2))
    note(page, corner.real, corner.imag + 3.6, 36, "front of print area", 1.95)


def side_view(page: Drawing, at: complex, scale: float) -> None:
    """The nozzle and the pen from the left, when the pen goes in. `at` is the pen's tip on the paper."""
    def draw(*points: complex, twice: float = 1.0) -> None:
        page.line(at + scale * np.conj(np.array(points)), shake=0.02, twice=twice)

    def box(x0: float, y0: float, x1: float, y1: float) -> None:
        draw(x0 + 1j * y0, x1 + 1j * y0, x1 + 1j * y1, x0 + 1j * y1, x0 + 1j * y0, twice=0.4)

    up = CONFIG.z_set
    head = AHEAD - 31
    draw(-33, AHEAD + 26)
    box(head, up + 9, AHEAD + 24, up + 72)
    draw(AHEAD - 5 + 1j * (up + 9), AHEAD - 1 + 1j * up, AHEAD + 1 + 1j * up, AHEAD + 5 + 1j * (up + 9))
    box(-13, up + 15, 13, up + 60)
    box(-21, up + 29, -13, up + 47)
    box(-33, up + 31, -21, up + 45)
    for y in (up + 40, up + 50):
        draw(13 + 1j * y, head + 1j * y, twice=0.4)
    draw(-5 + 1j * (up + 15), -5 + 17j, 0, 5 + 17j, 5 + 1j * (up + 15))
    draw(-5 + 1j * (up + 60), -5 + 1j * (up + 82), 5 + 1j * (up + 82), 5 + 1j * (up + 60))

    note(page, at.real + scale * (head + 14), at.imag - scale * (up + 37), 16, "head", 1.95, heavy=True)
    note(page, at.real - 7.5, at.imag - scale * (up + 72), 16, "pen", 1.95, heavy=True)
    note(page, at.real - 13.2, at.imag - scale * (up + 20), 16, "knob", 1.95, heavy=True)
    dimension(page, at + scale * complex(AHEAD + 9, -up), at + scale * complex(AHEAD + 9, 0), f"{up:.0f}", at + scale * complex(AHEAD + 12, -1.5))
    dimension(page, at + 2.2j, at + scale * AHEAD + 2.2j, f"{AHEAD:.0f}", at + scale * (AHEAD / 2) + complex(-1.6, 5.4))


def lifting(page: Drawing, at: complex, width: float, scale: float) -> None:
    """The way of the pen's tip: up between lines, and pressed on the paper to draw. `at` is on the paper, at the left."""
    page.line(at + np.array([0, width]), shake=0.03, twice=1.0)
    for start, stop in ((0.02, 0.30), (0.70, 0.98)):
        page.line(at + width * np.array([start, stop]) - 0.35j, shake=0.02, twice=1.0)
    top = -1j * scale * CONFIG.pen_lift
    x0, x1 = width * 0.30, width * 0.70
    page.dashes(at + x0 - 0.6j, at + x0 + top, 0.9)
    page.dashes(at + x0 + top, at + x1 + top, 0.9)
    page.dashes(at + x1 + top, at + x1 - 0.6j, 0.9)
    note(page, at.real + width * 0.05, at.imag + 3.8, 12, "draw", 1.95)
    note(page, at.real + width * 0.73, at.imag + 3.8, 12, "draw", 1.95)
    note(page, at.real + x0 + 2.2, at.imag + top.imag - 1.6, 12, "move", 1.95)
    dimension(page, at + width / 2 + top + 0.5j, at + width / 2 - 0.4j, f"{CONFIG.pen_lift:.0f}", at + width / 2 + 1.2 + top / 2 + 0.8j)


def printing() -> Drawing:
    page = Drawing(seed=6)
    note(page, 13, 19.5, 114, "Teach a printer to draw", 5)
    note(page, 13, 27, 114, "A steady hand is something you can build", 2.5, heavy=True)

    yard = Yard(60)
    printer(yard)
    around, above = math.radians(-62), math.radians(27)
    target = vec(BED / 2, 0, 90) / 60
    eye = target + 26 * vec(math.cos(around) * math.cos(above), math.sin(around) * math.cos(above), math.sin(above))
    view = View(eye, target, 9.4, (52, 73))
    page.model(yard.model, view, (13, 30, 97, 114), detail=0.8, resolution=11)

    def name(where: complex, title: str, text: str, to: complex) -> None:
        note(page, where.real, where.imag, 30, title, 3.5)
        note(page, where.real, where.imag + 5.4, 127 - where.real, text, 2.5)
        page.segment(where + complex(-1.5, -1.6), to, overshoot=0, shake=0.05)
        page.arc(to, 0.35, shake=0.01)

    def at(x: float, y: float, z: float) -> complex:
        return spot(view, x / 60, y / 60, z / 60)

    slide = -AHEAD - PEN.imag
    name(96 + 83j, "Pen", "a 0.25 mm fineliner", at(PEN.real, -AHEAD, 150))
    paper = on_bed(np.array([20 + 203j]))[0]
    name(96 + 101j, "Paper", "half a letter sheet", at(paper.real, paper.imag + slide, 0))

    note(page, 96, 36, 31, "First time", 3.5)
    note(page, 96, 41.4, 31, "After setup, do a dry run with no pen. Then calibrate on a letter sheet, and lay the paper on its marks.", 2.5)

    for x, title, text in (
        (13, "1. Paper", f"Lay it sideways, centred, {PAGE.y:.0f} mm from the front. Tape the corners."),
        (53, "2. Pen", "Pen out. Run setup. When it stops, rest the tip on the paper and lock it."),
        (93, "3. Draw", f"Run the page file. It takes about {MINUTES} minutes."),
    ):
        note(page, x, 121, 36, title, 3.5)
        note(page, x, 173, 35, text, 2.5)
    plan(page, 13.3 + 163.5j, 0.165)
    side_view(page, 66.5 + 158j, 0.3)
    lifting(page, 94 + 158j, 33, 5)

    note(page, 13, 197.5, 114, "Next page: change the paper, leave the pen in", 2.5)
    note(page, 13, 202.6, 114, "Pen out before it homes. Mount off before it heats", 2.5, heavy=True)
    return page


if __name__ == "__main__":
    file = Path(__file__).parent / "printing.svg"
    save(printing(), file)
    print(file)
