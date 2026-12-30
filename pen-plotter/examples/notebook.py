"""What every notebook page shares: its size, its lettering, its labels and its file."""

from __future__ import annotations

import cmath
from pathlib import Path

import numpy as np
import shapely

from penplot.text import layout_text
from scipy.ndimage import distance_transform_edt, label as label_spots, uniform_filter
from sketch import Drawing, View, vec

WIDTH, HEIGHT, MARGIN = 139.7, 215.9, 12.0  # half-letter, in mm
DARKEST, SPOT = 50.0, 3.0  # square mm that may be more than 80% ink, where detail is lost: in all, and in one place


def note(page: Drawing, x: float, y: float, width: float, text: str, size: float = 2.5, style: str = "drafting",
         align: str = "left", seed: int = 1, mirror: bool = False, natural: float | None = None, heavy: bool | None = None) -> None:
    """Lettering with its first line at about y.

    `heavy` letters are drawn again beside themselves, without lifting the pen, which makes them bolder. Titles, headings
    and names, from 3 mm up, always are. Say so for a smaller subtitle.
    """
    if heavy is None:
        heavy = size >= 3
    if natural is None:
        natural = 0 if style == "drafting" else 0.6
    strokes = layout_text(text, width, 200, size=size, line_height=size * 1.75, style=style, align=align,
                          natural=natural, seed=seed)[0]
    page.notes.append((len(page.strokes), len(page.strokes) + len(strokes), text))
    for s in strokes:
        s = complex(width, 0) - np.conj(s) if mirror else s
        if heavy:
            shift = (0.03 + 0.02 * size) * (1 + 1j)
            s = np.concatenate([s, s[::-1] + shift, *([s + 2 * shift] if size >= 4 else [])])  # a page title gets a third line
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


def name(page: Drawing, where: complex, title: str, text: str, to: complex, start: complex, width: float = 30) -> None:
    """The name of a part with a note under it, and a thin line from `where + start` that ends in a ring on the part."""
    note(page, where.real, where.imag, width, title, 3.5)
    note(page, where.real, where.imag + 5.4, width, text, 2.5)
    page.segment(where + start, to, overshoot=0, shake=0.05)
    page.arc(to, 0.35, shake=0.01)


def dimension(page: Drawing, a: complex, b: complex, text: str, at: complex) -> None:
    """A length between two points, with its size in mm written at `at`."""
    page.segment(a, b, overshoot=0, shake=0.02)
    along = (b - a) / abs(b - a)
    for tip, way in ((a, along), (b, -along)):
        page.line(tip + 0.9 * way * np.array([np.exp(0.5j), 0, np.exp(-0.5j)]), shake=0.01)
    note(page, at.real, at.imag, 20, text, 1.95)


def spot(view: View, *point: float) -> complex:
    x, y, _ = view.project(vec(*point))
    return complex(x, y)


def polar(center: complex, radius: float, angle: float) -> complex:
    return center + radius * cmath.exp(-1j * angle)


def ink(page: Drawing, window: float = 2.0) -> np.ndarray:
    """How much of the paper around each spot a 0.25 mm pen covers, from 0 to 1, in steps of 0.1 mm."""
    paper = np.ones((int(HEIGHT * 10) + 1, int(WIDTH * 10) + 1), bool)
    for s in page.strokes:
        along = np.concatenate([[0], np.cumsum(np.abs(np.diff(s)))])
        t = np.linspace(0, along[-1], int(along[-1] / 0.05) + 2)
        x, y = np.interp(t, along, s.real), np.interp(t, along, s.imag)
        paper[np.clip(np.rint(y * 10).astype(int), 0, paper.shape[0] - 1), np.clip(np.rint(x * 10).astype(int), 0, paper.shape[1] - 1)] = False
    return uniform_filter((distance_transform_edt(paper) <= 1.25).astype(float), int(window * 10))


def faults(page: Drawing, clear: float = 0.4, spot: float = SPOT) -> list[str]:
    """Lettering that anything else comes within `clear` mm of, and shading that is too dark."""
    lines = np.array([shapely.linestrings(np.column_stack([s.real, s.imag])) for s in page.strokes])
    tree, found = shapely.STRtree(lines), []
    for first, last, text in page.notes:
        letters = shapely.multilinestrings(lines[first:last])
        near = np.union1d(tree.query(letters, predicate="dwithin", distance=clear),
                          tree.query(shapely.convex_hull(letters), predicate="intersects"))  # through a gap in the text
        for k in near[(near < first) | (near >= last)]:
            x, y = shapely.get_coordinates(shapely.shortest_line(letters, lines[k]))[0]
            found.append(f"'{text[:30]}' is touched near ({x:.1f}, {y:.1f})")
    covered = ink(page)
    if (area := (covered > 0.8).sum() / 100) > DARKEST:
        y, x = np.unravel_index(covered.argmax(), covered.shape)
        found.append(f"the pen would fill in {area:.0f} square mm of hatching, first near ({x / 10:.0f}, {y / 10:.0f})")
    spots, _ = label_spots(covered > 0.8)
    for k in np.flatnonzero(np.bincount(spots.ravel())[1:] > 100 * spot) + 1:
        y, x = np.argwhere(spots == k).mean(0) / 10
        found.append(f"the pen would fill in a spot of {(spots == k).sum() / 100:.1f} square mm near ({x:.0f}, {y:.0f})")
    return found


def save(page: Drawing, path: Path, spot: float = SPOT) -> None:
    if found := faults(page, spot=spot):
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
