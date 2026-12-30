"""Lay out text as single pen strokes, using the Hershey fonts that ship with vpype.

Normal fonts are outlines, which a pen would trace as hollow letters. Hershey fonts
are the plotter standard because each letter is drawn along its centre line.
"""

from __future__ import annotations

import random
import unicodedata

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


def _glyph(char: str, font: _Font) -> tuple[list[Stroke], float]:
    """Strokes of one character from x = 0, and the distance to the next one."""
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


def _word_width(word: str, font: _Font) -> float:
    return sum(_glyph(char, font)[1] for char in word)


def _wrap(paragraph: str, font: _Font, width: float) -> list[str]:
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
    name = STYLES.get(style, style)
    if name not in FONT_NAMES:
        raise PlotError(f"unknown style '{style}': use {', '.join(STYLES)}")
    font = _Font.get(name)
    scale = size / _CAP_HEIGHT
    rng = random.Random(seed)

    text = unicodedata.normalize("NFC", text.translate(_REPLACE)).strip("\n")
    lines = [line for p in text.splitlines() for line in _wrap(p.rstrip(), font, width / scale)]

    # Room for the first line's capitals and accents, and the last line's tails.
    per_page = int((height - size * 1.8) / line_height + 1e-9) + 1
    if height < size * 1.8:
        raise PlotError("the text is too big for the paper")

    pages: list[list[Stroke]] = []
    for start in range(0, len(lines), per_page):
        page: list[Stroke] = []
        for row, line in enumerate(lines[start : start + per_page]):
            spare = width / scale - _word_width(line, font)
            x = {"left": 0.0, "center": spare / 2, "right": spare}[align]
            baseline = size * 1.35 + row * line_height
            drift = 0.0
            for char in line:
                strokes, advance = _glyph(char, font)
                drift = 0.8 * drift + natural * rng.gauss(0, 0.35)
                grow = 1 + natural * rng.gauss(0, 0.03)
                turn = np.exp(1j * natural * rng.gauss(0, 0.03))
                for stroke in strokes:
                    shape = (stroke - 1j * _BASELINE) * grow * turn + 1j * drift
                    page.append((shape + x) * scale + 1j * baseline)
                x += advance
        pages.append(page)
    return pages
