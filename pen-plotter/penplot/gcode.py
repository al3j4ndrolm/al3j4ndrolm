"""Write G-code. Nothing here heats, extrudes, or homes with a pen fitted."""

from __future__ import annotations

from collections.abc import Iterable

import numpy as np

from . import PlotError
from .config import Config, Page

# Every file starts cold, whatever the printer did before.
_COLD = ["M104 S0 ; hotend off", "M140 S0 ; bed off", "M107 ; fan off"]


def _nozzle(config: Config, page: Page, point: complex) -> tuple[float, float]:
    """Nozzle position that puts the pen on a point of the page."""
    if not (-1e-6 <= point.real <= page.width + 1e-6 and -1e-6 <= point.imag <= page.height + 1e-6):
        raise PlotError(f"the drawing leaves the paper at {point.real:.1f}, {point.imag:.1f} mm")
    bed_x, bed_y = page.to_bed(point.real, point.imag)
    x, y = bed_x - config.pen_offset_x, bed_y - config.pen_offset_y
    if not (config.x_min - 1e-6 <= x <= config.x_max + 1e-6 and config.y_min - 1e-6 <= y <= config.y_max + 1e-6):
        raise PlotError(f"the printer can't reach X{x:.1f} Y{y:.1f}")
    return x, y


def setup_gcode(config: Config, page: Page) -> str:
    """Home without a pen, then wait at the height where the pen is clamped."""
    x, y = _nozzle(config, page, complex(page.width / 2, page.height / 2))
    return "\n".join([
        "; penplot setup. TAKE THE PEN OUT BEFORE RUNNING THIS: it homes the printer.",
        *_COLD,
        "SET_IDLE_TIMEOUT TIMEOUT=7200 ; keep the motors on, so the position isn't lost",
        "G21",
        "G90",
        "G28",
        f"G1 Z{config.z_park:.2f} F{config.z_speed * 60:.0f}",
        f"G1 X{x:.2f} Y{y:.2f} F{config.travel_speed * 60:.0f}",
        f"G1 Z{config.z_set:.2f} F{config.z_speed * 60:.0f}",
        "M400",
        "M117 Fit pen, tip on paper",
        "",
    ])


def plot_gcode(config: Config, page: Page, strokes: Iterable[np.ndarray], *, dry_run: bool = False) -> str:
    """Draw strokes given in page coordinates.

    It never homes. If setup hasn't run, Klipper refuses the first move.
    """
    z_up = config.z_park if dry_run else config.z_up
    z_down = z_up if dry_run else config.z_down
    lift = f"G1 Z{z_up:.2f} F{config.z_speed * 60:.0f}"
    drop = f"G1 Z{z_down:.2f} F{config.z_speed * 60:.0f}"

    body: list[str] = []
    for stroke in strokes:
        moves: list[str] = []
        for point in stroke:
            x, y = _nozzle(config, page, complex(point))
            move = f"X{x:.2f} Y{y:.2f}"
            if not moves or move != moves[-1]:
                moves.append(move)
        body.append(f"G0 {moves[0]} F{config.travel_speed * 60:.0f}")
        body.append(drop)
        body.append(f"G1 {moves[1] if len(moves) > 1 else moves[0]} F{config.draw_speed * 60:.0f}")
        body += [f"G1 {move}" for move in moves[2:]]
        body.append(lift)
    if not body:
        raise PlotError("there is nothing to draw")

    return "\n".join([
        "; penplot drawing. Run setup.gcode first. This file does not home." + (" DRY RUN." if dry_run else ""),
        *_COLD,
        "G21",
        "G90",
        f"M204 S{config.acceleration:.0f}",
        lift,
        *body,
        f"G1 Z{config.z_park:.2f} F{config.z_speed * 60:.0f}",
        f"G0 Y{config.y_max:.2f} F{config.travel_speed * 60:.0f} ; bring the paper forward",
        "M400",
        "M117 Done. Pen out before homing",
        "",
    ])


def plot_seconds(config: Config, strokes: list[np.ndarray]) -> float:
    """Rough drawing time, ignoring acceleration."""
    drawn = sum(float(np.abs(np.diff(s)).sum()) for s in strokes)
    travel = sum(abs(complex(b[0]) - complex(a[-1])) for a, b in zip(strokes, strokes[1:]))
    lifts = 2 * len(strokes) * (config.pen_lift + config.pen_press) / config.z_speed
    return drawn / config.draw_speed + travel / config.travel_speed + lifts
