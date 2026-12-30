"""What every notebook page shares: its size, its lettering, its labels and its file."""

from __future__ import annotations

import cmath
from pathlib import Path

import numpy as np

from penplot.text import layout_text
from sketch import Drawing, View, vec

WIDTH, HEIGHT, MARGIN = 139.7, 215.9, 12.0  # half-letter, in mm


def note(page: Drawing, x: float, y: float, width: float, text: str, size: float = 1.95, style: str = "drafting",
         align: str = "left", seed: int = 1, mirror: bool = False, natural: float | None = None) -> None:
    """Lettering with its first line at about y."""
    if natural is None:
        natural = 0 if style == "drafting" else 0.6
    strokes = layout_text(text, width, 200, size=size, line_height=size * 1.75, style=style, align=align,
                          natural=natural, seed=seed)[0]
    for s in strokes:
        s = complex(width, 0) - np.conj(s) if mirror else s
        page.strokes.append(s + complex(x, y - 1.7 * size))


def label(page: Drawing, text: str, at: complex, to: complex, size: float = 3.0, style: str = "drafting",
          leave: complex | None = None) -> None:
    """A letter or a name with a thin line to what it names."""
    if len(text) == 1:
        side = 1 if to.real > at.real else -1
        page.segment(at + complex(side * 1.8, 0), to, overshoot=0, shake=0.06)
        note(page, at.real - 1.2, at.imag + 1.2, 8, text, size=size, style=style, seed=ord(text))
    else:  # a name; its line leaves from the left, or from `leave`, measured from `at`
        page.segment(at + (-1.5 if leave is None else leave), to, overshoot=0, shake=0.06)
        page.arc(to, 0.35, shake=0.01)
        note(page, at.real, at.imag + size * 0.4, WIDTH - MARGIN - at.real, text, size=size, style=style, seed=ord(text[0]))


def spot(view: View, *point: float) -> complex:
    x, y, _ = view.project(vec(*point))
    return complex(x, y)


def polar(center: complex, radius: float, angle: float) -> complex:
    return center + radius * cmath.exp(-1j * angle)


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
