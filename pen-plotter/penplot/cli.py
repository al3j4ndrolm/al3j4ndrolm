"""Command line: penplot setup | calibrate | text | svg"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

from . import PlotError
from .config import PAPERS, Config, Page, place_page
from .gcode import plot_gcode, setup_gcode
from .route import route
from .svg import load_svg, write_preview
from .text import HANDWRITING, STYLES, layout_text
from .timing import plot_seconds


def calibration_strokes(page: Page) -> list[np.ndarray]:
    """Corner marks where the paper goes, a centre cross, and a 50 mm square."""
    w, h, arm = page.width, page.height, 10.0
    corners = [(0, 0, 1, 1), (w, 0, -1, 1), (w, h, -1, -1), (0, h, 1, -1)]
    strokes = [
        np.array([complex(x + arm * dx, y), complex(x, y), complex(x, y + arm * dy)])
        for x, y, dx, dy in corners
    ]
    c = complex(w / 2, h / 2)
    strokes += [np.array([c - 5, c + 5]), np.array([c - 5j, c + 5j])]
    strokes.append(np.array([c + 25 * d for d in (-1 - 1j, 1 - 1j, 1 + 1j, -1 + 1j, -1 - 1j)]))
    return strokes


def _parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("-c", "--config", type=Path, help="settings file (TOML)")
    common.add_argument("-p", "--paper", help=f"{', '.join(PAPERS)}, or WIDTHxHEIGHT in mm")
    common.add_argument("--landscape", action="store_true", help="use the paper's long side as its width")

    drawing = argparse.ArgumentParser(add_help=False, parents=[common])
    drawing.add_argument("-o", "--output", type=Path, default=Path("plot.gcode"))
    drawing.add_argument("--dry-run", action="store_true", help="make every move with the pen held high")

    parser = argparse.ArgumentParser(prog="penplot", description="Write and draw with a pen on a Klipper 3D printer.")
    commands = parser.add_subparsers(dest="command", required=True)

    setup = commands.add_parser("setup", parents=[common], help="home, then wait for the pen to be fitted")
    setup.add_argument("-o", "--output", type=Path, default=Path("setup.gcode"))

    commands.add_parser("calibrate", parents=[drawing], help="draw where the paper goes, and a 50 mm square")

    text = commands.add_parser("text", parents=[drawing], help="write text")
    text.add_argument("text", nargs="?", help="what to write, or - to read it from stdin")
    text.add_argument("-f", "--file", type=Path, help="write a text file instead")
    text.add_argument("-s", "--style", default="print", help=f"{', '.join([*STYLES, *HANDWRITING])} (default: print)")
    text.add_argument("--size", type=float, default=5.0, help="height of a capital in mm (default: 5)")
    text.add_argument("--line-height", type=float, help="mm between lines (default: twice the size)")
    text.add_argument("--align", choices=["left", "center", "right"], default="left")
    text.add_argument("--natural", type=float, default=0.0, help="0 to 1: how uneven, like handwriting")
    text.add_argument("--seed", type=int, default=1, help="another number gives other unevenness")

    svg = commands.add_parser("svg", parents=[drawing], help="draw an SVG file")
    svg.add_argument("file", type=Path)
    svg.add_argument("--scale", type=float, help="1 keeps its real size (default: fit the paper)")
    return parser


def _text(args: argparse.Namespace) -> str:
    if (args.text is None) == (args.file is None):
        raise PlotError("give either some text or --file")
    if args.file is not None:
        try:
            return args.file.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError) as error:
            raise PlotError(f"can't read {args.file}: {error}") from None
    return sys.stdin.read() if args.text == "-" else args.text


def _run(args: argparse.Namespace) -> None:
    config = Config.load(args.config, paper=args.paper)
    page = place_page(config, args.landscape)

    if args.command == "setup":
        args.output.write_text(setup_gcode(config, page), encoding="utf-8")
        print(f"{args.output}: take the pen out, then run this first")
        return

    inner = (page.width - 2 * config.margin, page.height - 2 * config.margin)
    if args.command == "calibrate":
        pages = [calibration_strokes(page)]
    else:
        if min(inner) <= 0:
            raise PlotError("the margins leave no room on this paper")
        if args.command == "text":
            if not 0 <= args.natural <= 1:
                raise PlotError("--natural must be from 0 to 1")
            pages = [route(strokes) for strokes in layout_text(
                _text(args), *inner, size=args.size, line_height=args.line_height,
                style=args.style, align=args.align, natural=args.natural, seed=args.seed,
            )]
        else:
            pages = [load_svg(args.file, *inner, scale=args.scale)]
        offset = complex(config.margin, config.margin)
        pages = [[stroke + offset for stroke in strokes] for strokes in pages]
    pages = [strokes for strokes in pages if strokes]
    if not pages:
        raise PlotError("there is nothing to draw")

    # Build every page before writing any, so an error leaves no partial set.
    results = [(strokes, plot_gcode(config, page, strokes, dry_run=args.dry_run)) for strokes in pages]
    for number, (strokes, gcode) in enumerate(results, start=1):
        path = args.output
        if len(results) > 1:
            path = path.with_name(f"{path.stem}-{number}{path.suffix}")
        path.write_text(gcode, encoding="utf-8")
        preview = path.with_suffix(".svg")
        if args.command == "svg" and preview.resolve() == args.file.resolve():
            preview = path.with_name(f"{path.stem}-preview.svg")
        write_preview(preview, strokes, page)
        print(f"{path}: about {plot_seconds(gcode) / 60:.1f} min, preview in {preview}")
    if page.turned:
        print("The paper lies sideways, with the top of the page to the left.")


def main() -> int:
    args = _parser().parse_args()
    try:
        _run(args)
    except (PlotError, OSError) as error:
        print(f"penplot: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
