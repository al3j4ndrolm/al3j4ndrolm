"""Printer, pen and paper settings. All lengths are mm, all speeds mm/s."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, fields
from pathlib import Path

from . import PlotError

PAPERS = {
    "half-letter": (139.7, 215.9),
    "a5": (148.0, 210.0),
    "a6": (105.0, 148.0),
    "index-card": (76.2, 127.0),
}


@dataclass(frozen=True)
class Config:
    # Nozzle travel. The defaults are the Neptune 4 Pro's print area.
    x_min: float = 0.0
    x_max: float = 225.0
    y_min: float = 0.0
    y_max: float = 225.0

    # Where the pen tip is, relative to the nozzle. Negative y is the front.
    pen_offset_x: float = 0.0
    pen_offset_y: float = -51.0

    # Nozzle heights. The pen is clamped with its tip on the paper at z_set, so
    # going below z_set presses the pen's spring and going above lifts the pen.
    z_set: float = 10.0
    pen_press: float = 1.0
    pen_lift: float = 3.0
    z_park: float = 40.0

    draw_speed: float = 40.0
    travel_speed: float = 120.0
    z_speed: float = 20.0  # the most a stock Neptune 4 allows
    acceleration: float = 1500.0

    paper: str = "half-letter"
    margin: float = 12.0

    def __post_init__(self) -> None:
        for name in ("draw_speed", "travel_speed", "z_speed", "acceleration", "pen_lift"):
            if getattr(self, name) <= 0:
                raise PlotError(f"{name} must be greater than 0")
        if self.pen_press < 0 or self.margin < 0:
            raise PlotError("pen_press and margin can't be negative")
        if self.x_min >= self.x_max or self.y_min >= self.y_max:
            raise PlotError("x_max and y_max must be greater than x_min and y_min")
        # Pressing further than this would bring the nozzle and mount near the paper.
        if self.z_down < 5:
            raise PlotError("z_set - pen_press must be at least 5, to keep the nozzle off the paper")
        if self.z_park < self.z_up:
            raise PlotError("z_park must be at least z_set + pen_lift")

    @property
    def z_down(self) -> float:
        return self.z_set - self.pen_press

    @property
    def z_up(self) -> float:
        return self.z_set + self.pen_lift

    @property
    def reach(self) -> tuple[float, float, float, float]:
        """The part of the bed (x0, y0, x1, y1) that both pen and bed cover."""
        return (
            max(0.0, self.x_min + self.pen_offset_x),
            max(0.0, self.y_min + self.pen_offset_y),
            min(self.x_max, self.x_max + self.pen_offset_x),
            min(self.y_max, self.y_max + self.pen_offset_y),
        )

    @classmethod
    def load(cls, path: Path | None, **overrides: object) -> Config:
        values: dict[str, object] = {}
        if path is not None:
            try:
                values = tomllib.loads(path.read_text(encoding="utf-8"))
            except FileNotFoundError:
                raise PlotError(f"settings file not found: {path}") from None
            except (tomllib.TOMLDecodeError, UnicodeDecodeError) as error:
                raise PlotError(f"{path}: {error}") from None
        types = {field.name: field.type for field in fields(cls)}
        for name, value in values.items():
            if name not in types:
                raise PlotError(f"{path}: unknown setting '{name}'")
            is_number = isinstance(value, (int, float)) and not isinstance(value, bool)
            if (types[name] == "float") != is_number or not isinstance(value, (int, float, str)):
                raise PlotError(f"{path}: '{name}' has the wrong type")
        values.update({k: v for k, v in overrides.items() if v is not None})
        return cls(**values)


@dataclass(frozen=True)
class Page:
    """A sheet lying on the bed.

    Drawings use page coordinates: origin at the top left, y down, as in SVG.
    """

    width: float
    height: float
    x: float  # bed position of the sheet's front-left corner
    y: float
    turned: bool  # the top of the page points to the left of the bed

    def to_bed(self, x: float, y: float) -> tuple[float, float]:
        if self.turned:
            return self.x + y, self.y + x
        return self.x + x, self.y + self.height - y


def place_page(config: Config, landscape: bool = False) -> Page:
    """Centre the paper in the pen's reach, turning it if it only fits sideways."""
    if config.paper in PAPERS:
        width, height = PAPERS[config.paper]
    else:
        try:
            width, height = (float(v) for v in config.paper.lower().split("x"))
        except ValueError:
            names = ", ".join(PAPERS)
            raise PlotError(f"unknown paper '{config.paper}': use {names} or WIDTHxHEIGHT in mm") from None
        if not (0 < width < 10_000 and 0 < height < 10_000):
            raise PlotError("the paper's width and height must be positive")
    if landscape:
        width, height = max(width, height), min(width, height)
    x0, y0, x1, y1 = config.reach
    for turned in (False, True):
        w, h = (height, width) if turned else (width, height)
        if w <= x1 - x0 and h <= y1 - y0:
            return Page(width, height, (x0 + x1 - w) / 2, (y0 + y1 - h) / 2, turned)
    raise PlotError(
        f"{width:g} x {height:g} mm paper doesn't fit: the pen reaches "
        f"{x1 - x0:g} x {y1 - y0:g} mm. Fold it, or use a smaller sheet"
    )
