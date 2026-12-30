"""Read SVG drawings, and write previews of what the pen will do."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import vpype
from vpype_cli import execute

from . import PlotError
from .config import Page

_PX_PER_MM = 96 / 25.4


def load_svg(path: Path, width: float, height: float, *, scale: float | None = None) -> list[np.ndarray]:
    """Return the drawing's lines in mm, centred in width x height.

    Without `scale` the drawing is fitted to that area; with it, 1 is its real size.
    """
    try:
        document = vpype.read_multilayer_svg(str(path), quantization=0.05 * _PX_PER_MM, crop=False)
    except FileNotFoundError:
        raise PlotError(f"drawing not found: {path}") from None
    except Exception as error:  # svgelements raises many types on a bad file
        raise PlotError(f"can't read {path}: {error}") from None
    if document.is_empty():
        raise PlotError(f"{path} has no lines. Convert any text or image in it to paths first")

    # The usual plotter clean-up: join lines that are less than a pen's width apart, as each
    # lift takes about half a second, then shorten pen-up travel.
    document = execute("linemerge -t 0.25mm linesort linesimplify -t 0.03mm", document)
    lines = [np.asarray(line) / _PX_PER_MM for layer in document.layers.values() for line in layer]

    points = np.concatenate(lines)
    x0, x1 = points.real.min(), points.real.max()
    y0, y1 = points.imag.min(), points.imag.max()
    fit = min(
        width / (x1 - x0) if x1 > x0 else np.inf,
        height / (y1 - y0) if y1 > y0 else np.inf,
    )
    if scale is None:
        scale = fit if np.isfinite(fit) else 1.0
    if scale <= 0:
        raise PlotError("the scale must be greater than 0")
    if scale > fit * 1.001:
        raise PlotError("the drawing is bigger than the paper inside its margins")
    scale = min(scale, fit)  # a drawing that just fills the area can be over by a rounding error
    middle = complex((x0 + x1) / 2, (y0 + y1) / 2)
    return [(line - middle) * scale + complex(width / 2, height / 2) for line in lines]


def write_preview(path: Path, strokes: list[np.ndarray], page: Page) -> None:
    """Save the page as an SVG, with pen-up moves in light blue."""

    def polyline(points: np.ndarray, style: str) -> str:
        coords = " ".join(f"{p.real:.2f},{p.imag:.2f}" for p in points)
        return f'<polyline points="{coords}" {style}/>'

    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{page.width}mm" height="{page.height}mm" '
        f'viewBox="0 0 {page.width} {page.height}" fill="none" stroke-linecap="round" stroke-linejoin="round">',
        '<rect width="100%" height="100%" fill="white"/>',
    ]
    for before, after in zip(strokes, strokes[1:]):
        out.append(polyline(np.array([before[-1], after[0]]), 'stroke="#9cf" stroke-width="0.1"'))
    out += [polyline(stroke, 'stroke="#124" stroke-width="0.5"') for stroke in strokes]
    path.write_text("\n".join([*out, "</svg>\n"]), encoding="utf-8")
