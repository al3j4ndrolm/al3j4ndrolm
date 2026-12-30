"""Lay out text as single pen strokes, using the Hershey fonts that ship with vpype.

Normal fonts are outlines, which a pen would trace as hollow letters. Hershey fonts
are the plotter standard because each letter is drawn along its centre line. The
handwriting styles come from single-stroke SVG fonts in the fonts folder.
"""

from __future__ import annotations

import html
import math
import random
import re
import unicodedata
from functools import cache
from pathlib import Path

import numpy as np
from vpype.text import FONT_NAMES, _Font

from . import PlotError

# Hershey units: capitals run from y = -12 down to the baseline at y = 9.
_BASELINE = 9.0
_CAP_HEIGHT = 21.0

# The latin fonts. The others map keys to Greek, Japanese, music symbols and so on.
STYLES = {
    "print": "futural",
    "bold": "futuram",
    "cursive": "scripts",
    "cursive-bold": "scriptc",
    "serif": "timesr",
    "italic": "timesi",
}

# Handwriting: the font file, and the height of its capitals in its own units.
HANDWRITING = {
    "drafting": ("EMSReadability.svg", 630),
    "architect": ("EMSTech.svg", 677),
    "hand": ("EMSFelix.svg", 665),
    "quill": ("EMSSociety.svg", 820),
    "casual": ("EMSCasualHand.svg", 780),
}

_REPLACE = str.maketrans({
    "\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"',
    "\u2013": "-", "\u2014": "-", "\u2212": "-", "\u2026": "...",
    "\u2022": "*", "\u00a0": " ", "\t": "    ", "\u00d7": "x",
})

# Accents as strokes, centred on x = 0, with y = 0 at the bottom of the mark.
_ABOVE = {
    "\u0301": [[(-1, 0), (2, -4)]],
    "\u0300": [[(1, 0), (-2, -4)]],
    "\u0302": [[(-3, 0), (0, -3.5), (3, 0)]],
    "\u030c": [[(-3, -3.5), (0, 0), (3, -3.5)]],
    "\u0303": [[(-4, 0), (-3, -2), (-1.5, -2.5), (1.5, -0.5), (3, -1), (4, -3)]],
    "\u0308": [[(-3, -1), (-2.4, -1.6)], [(2.4, -1), (3, -1.6)]],
    "\u030a": [[(0, 0), (1.8, -1.8), (0, -3.6), (-1.8, -1.8), (0, 0)]],
}
_BELOW = {"\u0327": [[(0, 0), (1, 1.5), (0.5, 3.5), (-2, 4)]]}

Stroke = np.ndarray


class _SvgFont:
    """An SVG font's glyphs, in Hershey units so both kinds are laid out alike."""

    def __init__(self, file: str, cap_height: float):
        source = (Path(__file__).parent / "fonts" / file).read_text(encoding="utf-8")
        scale = _CAP_HEIGHT / cap_height
        self.glyphs: dict[str, tuple[list[Stroke], float]] = {}
        for tag in re.findall(r"<glyph\s([^>]*)/>", source):
            fields = dict(re.findall(r'([\w-]+)="([^"]*)"', tag))
            strokes = [np.conj(s) * scale + 1j * _BASELINE for s in _path_strokes(fields.get("d", ""))]
            char = html.unescape(fields.get("unicode", ""))
            self.glyphs[char] = strokes, float(fields.get("horiz-adv-x", 378)) * scale


def _path_strokes(path: str) -> list[Stroke]:
    """The strokes of an SVG path that only uses M, L and C, as these fonts do."""
    strokes: list[list[complex]] = []
    for command, numbers in re.findall(r"([MLC])([^MLC]*)", path):
        values = [float(n) for n in numbers.split()]
        points = [complex(x, y) for x, y in zip(values[::2], values[1::2])]
        if command == "M":
            strokes.append(points)
        elif command == "L":
            strokes[-1] += points
        else:
            for b, c, d in zip(points[::3], points[1::3], points[2::3]):
                a = strokes[-1][-1]
                strokes[-1] += [
                    a * (1 - t) ** 3 + 3 * b * t * (1 - t) ** 2 + 3 * c * t**2 * (1 - t) + d * t**3
                    for t in (0.125, 0.25, 0.375, 0.5, 0.625, 0.75, 0.875, 1.0)
                ]
    return [np.array(s) for s in strokes if len(s) > 1]


@cache
def _font(style: str) -> _Font | _SvgFont:
    if style in HANDWRITING:
        return _SvgFont(*HANDWRITING[style])
    name = STYLES.get(style, style)
    if name not in FONT_NAMES:
        raise PlotError(f"unknown style '{style}': use {', '.join([*STYLES, *HANDWRITING])}")
    return _Font.get(name)


def _glyph(char: str, font: _Font | _SvgFont) -> tuple[list[Stroke], float]:
    """Strokes of one character from x = 0, and the distance to the next one."""
    if isinstance(font, _SvgFont):
        if char not in font.glyphs:
            raise PlotError(f"can't write '{char}' (U+{ord(char[0]):04X}): this handwriting doesn't have it")
        return font.glyphs[char]

    if char in "¿¡":
        strokes, advance = _glyph("?" if char == "¿" else "!", font)
        centre = advance / 2 + 1j * (_BASELINE - _CAP_HEIGHT / 2)
        return [2 * centre - s for s in strokes], advance

    base, *marks = unicodedata.normalize("NFD", char)
    if not " " <= base <= "~" or any(m not in _ABOVE and m not in _BELOW for m in marks):
        raise PlotError(f"can't write '{char}' (U+{ord(char[0]):04X}): the pen fonts only have latin letters")
    glyph = font.glyphs[ord(base) - 32]
    strokes = [np.asarray(line) - glyph.lt for line in glyph.lines]
    if marks and strokes:
        if base == "i" and "\u0327" not in marks:
            # The accent takes the place of the dot.
            strokes = [s for s in strokes if s.imag.max() > -5] or strokes
        points = np.concatenate(strokes)
        middle = (points.real.min() + points.real.max()) / 2
        for mark in marks:
            above = mark in _ABOVE
            y = points.imag.min() - 2 if above else _BASELINE
            for stroke in (_ABOVE if above else _BELOW)[mark]:
                strokes.append(np.array([complex(middle + dx, y + dy) for dx, dy in stroke]))
    return strokes, glyph.rt - glyph.lt


def _word_width(word: str, font: _Font | _SvgFont) -> float:
    return sum(_glyph(char, font)[1] for char in word)


def _wrap(paragraph: str, font: _Font | _SvgFont, width: float) -> list[str]:
    """Break a paragraph into lines, splitting only words longer than a whole line."""
    indent = paragraph[: len(paragraph) - len(paragraph.lstrip(" "))]
    lines, line = [], indent
    for word in paragraph.split():
        joined = line + word if not line.strip() else f"{line} {word}"
        if _word_width(joined, font) <= width:
            line = joined
            continue
        if line.strip():
            lines.append(line)
        line = word
        while _word_width(line, font) > width:
            cut = len(line) - 1
            while cut > 1 and _word_width(line[:cut], font) > width:
                cut -= 1
            if cut < 1:
                raise PlotError("the text is too big for the paper")
            lines.append(line[:cut])
            line = line[cut:]
    return [*lines, line]


class _Hand:
    """The unevenness of handwriting. `amount` 0 leaves every letter as the font has it."""

    def __init__(self, amount: float, seed: int):
        self.amount = amount
        self.rng = random.Random(seed)
        self.slant = self.lift = 0.0

    def vary(self, spread: float) -> float:
        return self.amount * max(-2.0, min(2.0, self.rng.gauss(0, 1))) * spread

    def advance(self, char: str, advance: float) -> float:
        return advance * (1 + self.vary(0.18 if char == " " else 0.035))

    def letter(self, strokes: list[Stroke]) -> list[Stroke]:
        """Reshape one letter, given relative to the baseline."""
        # Slant and height wander slowly along a line, as a hand does.
        self.slant = 0.85 * self.slant + self.vary(0.03)
        self.lift = 0.85 * self.lift + self.vary(0.3)
        wide, tall = 1 + self.vary(0.05), 1 + self.vary(0.045)
        bend_x, bend_y = self.vary(0.45), self.vary(0.45)
        phase_x, phase_y = (self.rng.uniform(0, 2 * math.pi) for _ in range(2))
        shaped = []
        for stroke in strokes:
            x, y = stroke.real, stroke.imag
            shaped.append(
                (x * wide - y * self.slant + bend_x * np.sin(y / 6 + phase_x))
                + 1j * (y * tall + bend_y * np.sin(x / 6 + phase_y) + self.lift)
            )
        return shaped


def layout_text(
    text: str,
    width: float,
    height: float,
    *,
    size: float = 5.0,
    line_height: float | None = None,
    style: str = "print",
    align: str = "left",
    natural: float = 0.0,
    seed: int = 1,
) -> list[list[Stroke]]:
    """Return one list of strokes per page, in mm from the top left of the text area.

    `size` is the height of a capital. `natural` from 0 to 1 adds the small
    irregularities of handwriting, the same ones each time for a given seed.
    """
    if size <= 0:
        raise PlotError("the text size must be greater than 0")
    line_height = line_height if line_height is not None else size * 2
    if line_height <= 0:
        raise PlotError("the line height must be greater than 0")
    font = _font(style)
    scale = size / _CAP_HEIGHT
    hand = _Hand(natural, seed)

    text = unicodedata.normalize("NFC", text.translate(_REPLACE)).strip("\n")
    if style == "drafting":  # all capitals, as on engineering drawings
        text = text.upper()
    lines = [line for p in text.splitlines() for line in _wrap(p.rstrip(), font, width / scale)]

    # Room for the first line's capitals and accents, and the last line's tails.
    above, below = (1.7, 0.7) if style in HANDWRITING else (1.35, 0.45)
    per_page = int((height - size * (above + below)) / line_height + 1e-9) + 1
    if height < size * (above + below):
        raise PlotError("the text is too big for the paper")

    pages: list[list[Stroke]] = []
    for start in range(0, len(lines), per_page):
        page: list[Stroke] = []
        for row, line in enumerate(lines[start : start + per_page]):
            spare = width / scale - _word_width(line, font)
            x = {"left": 0.0, "center": spare / 2, "right": spare}[align]
            baseline = size * above + row * line_height
            tilt = hand.vary(0.004)
            x += hand.vary(4)
            for char in line:
                strokes, advance = _glyph(char, font)
                for shape in hand.letter([s - 1j * _BASELINE for s in strokes]):
                    page.append((shape + x * (1 + 1j * tilt)) * scale + 1j * baseline)
                x += hand.advance(char, advance)
        pages.append(page)
    return pages
