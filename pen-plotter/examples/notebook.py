"""What every notebook page shares: its size, its lettering, its labels and its file."""

from __future__ import annotations

import cmath
from pathlib import Path

import numpy as np
import shapely

from penplot.text import layout_text
from sketch import Drawing, View, vec

WIDTH, HEIGHT, MARGIN = 139.7, 215.9, 12.0  # half-letter, in mm


def note(page: Drawing, x: float, y: float, width: float, text: str, size: float = 2.5, style: str = "drafting",
         align: str = "left", seed: int = 1, mirror: bool = False, natural: float | None = None, heavy: bool = False) -> None:
    """Lettering with its first line at about y. `heavy` letters are drawn there and back, for titles."""
    if natural is None:
        natural = 0 if style == "drafting" else 0.6
    strokes = layout_text(text, width, 200, size=size, line_height=size * 1.75, style=style, align=align,
                          natural=natural, seed=seed)[0]
    page.notes.append((len(page.strokes), len(page.strokes) + len(strokes), text))
    for s in strokes:
        s = complex(width, 0) - np.conj(s) if mirror else s
        if heavy:
            s = np.concatenate([s, s[::-1] + 0.13 + 0.13j])
        page.strokes.append(s + complex(x, y - 1.7 * size))


def label(page: Drawing, text: str, at: complex, to: complex, size: float = 3.5, style: str = "drafting",
          leave: complex | None = None) -> None:
    """A letter or a name with a thin line to what it names."""
    if len(text) == 1:
        side = 1 if to.real > at.real else -1
        page.segment(at + complex(side * 2.7, 0), to, overshoot=0, shake=0.06)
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


def faults(page: Drawing, clear: float = 0.4) -> list[str]:
    """Lettering that anything else crosses, or comes within `clear` mm of."""
    lines = np.array([shapely.linestrings(np.column_stack([s.real, s.imag])) for s in page.strokes])
    tree, found = shapely.STRtree(lines), []
    for first, last, text in page.notes:
        letters = shapely.multilinestrings(lines[first:last])
        near = np.union1d(tree.query(letters, predicate="dwithin", distance=clear),
                          tree.query(shapely.convex_hull(letters), predicate="intersects"))  # through a gap in the text
        for k in near[(near < first) | (near >= last)]:
            x, y = shapely.get_coordinates(shapely.shortest_line(letters, lines[k]))[0]
            found.append(f"'{text[:30]}' is touched near ({x:.1f}, {y:.1f})")
    return found


def save(page: Drawing, path: Path) -> None:
    if found := faults(page):
        raise ValueError(f"{path.name}: " + "; ".join(found))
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
