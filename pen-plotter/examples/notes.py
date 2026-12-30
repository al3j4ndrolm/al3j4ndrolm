"""Draw a page of calculus notes and a page of physics problems as pen strokes.

    python examples/notes.py
    penplot svg examples/calculus.svg --scale 1 -o calculus.gcode

Formulas use a small part of LaTeX: ^ _ \\frac \\sqrt \\int \\lim and the names in SYMBOLS.
"""

from __future__ import annotations

import cmath
import math
import random
import re
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from vpype.text import _Font

from penplot.text import _BASELINE, _CAP_HEIGHT, _glyph

WIDTH, HEIGHT = 139.7, 215.9  # half-letter, in mm
MARGIN = 12.0

# LaTeX name -> the font and key that hold the symbol.
SYMBOLS = {
    "alpha": ("greeks", "a"), "beta": ("greeks", "b"),
    "mu": ("greeks", "l"), "pi": ("greeks", "p"), "Delta": ("greeks", "D"),
    "Sigma": ("greeks", "R"), "cdot": ("mathlow", "$"), "times": ("mathlow", "#"),
    "pm": ("mathlow", "!"), "infty": ("mathlow", "_"), "to": ("mathlow", "i"),
    "deg": ("mathlow", "`"),
}
SPACED = {"=", "+", "-", "to", "times", "approx", "pm"}
WORDS = {"sin", "cos", "tan", "ln"}


@dataclass
class Box:
    """Strokes around a baseline at y = 0, with y down."""

    width: float = 0.0
    up: float = 0.0
    down: float = 0.0
    strokes: list[np.ndarray] = field(default_factory=list)

    def add(self, other: Box, x: float, y: float = 0.0) -> None:
        self.strokes += [s + complex(x, y) for s in other.strokes]
        self.width = max(self.width, x + other.width)
        self.up = max(self.up, other.up - y)
        self.down = max(self.down, other.down + y)


def _bezier(a: complex, b: complex, c: complex, d: complex) -> np.ndarray:
    t = np.linspace(0, 1, 14)
    return a * (1 - t) ** 3 + 3 * b * t * (1 - t) ** 2 + 3 * c * t**2 * (1 - t) + d * t**3


class Writer:
    def __init__(self, natural: float = 0.25, seed: int = 4):
        self.natural = natural
        self.rng = random.Random(seed)

    def char(self, key: str, size: float, font: str = "futural", slant: float = 0.0) -> Box:
        if font == "futural":
            strokes, advance = _glyph(key, _Font.get(font))
        else:
            glyph = _Font.get(font).glyphs[ord(key) - 32]
            strokes, advance = [np.asarray(s) - glyph.lt for s in glyph.lines], glyph.rt - glyph.lt
        scale = size / _CAP_HEIGHT
        turn = cmath.exp(1j * self.rng.gauss(0, 0.03) * self.natural)
        lift = 1j * self.rng.gauss(0, 0.5) * self.natural
        box = Box(advance * scale, size, 0.0)
        for s in strokes:
            s = (s - 1j * _BASELINE) * turn + lift
            box.strokes.append((s - slant * s.imag) * scale)
            box.down = max(box.down, float(s.imag.max()) * scale)
        return box

    def text(self, text: str, size: float) -> Box:
        """Words, with formulas between dollar signs."""
        box = Box()
        for i, part in enumerate(text.split("$")):
            if i % 2:
                box.add(self.math(part, size), box.width)
            else:
                for char in part:
                    box.add(self.char(char, size), box.width)
        return box

    def math(self, source: str, size: float) -> Box:
        tokens = re.findall(r"\\[A-Za-z]+|\\.|\S", source)
        box = self._row(tokens, size)
        assert not tokens, f"unbalanced braces in {source}"
        return box

    def _group(self, tokens: list[str], size: float) -> Box:
        if tokens[0] != "{":
            return self._row([tokens.pop(0)], size)
        tokens.pop(0)
        return self._row(tokens, size)

    def _row(self, tokens: list[str], size: float) -> Box:
        box = Box()
        while tokens:
            token = tokens.pop(0)
            if token == "}":
                break
            if token in "^_":
                raise ValueError("a power or index needs something before it")
            is_word = token.removeprefix("\\") in WORDS
            if is_word and box.width:
                box.width += size * 0.2
            atom, corner = self._atom(token, tokens, size)
            start = box.width
            box.add(atom, start)
            # Powers and indexes stack over each other, next to what they belong to.
            while tokens and tokens[0] in ("^", "_"):
                power = tokens.pop(0) == "^"
                script = self._group(tokens, size * 0.62)
                if power:
                    x, y = corner[0], -(atom.up - script.down - size * 0.35)
                else:
                    x, y = corner[1], atom.down + size * 0.3 if atom.up > size * 1.3 else size * 0.38
                box.add(script, start + x + size * 0.08, y)
            if is_word:
                box.width += size * 0.2
        return box

    def _atom(self, token: str, tokens: list[str], size: float) -> tuple[Box, tuple[float, float]]:
        name = token.removeprefix("\\")
        box = Box()
        if name == "frac":
            top, bottom = (self._group(tokens, size * 0.88) for _ in range(2))
            width, gap = max(top.width, bottom.width) + size * 0.4, size * 0.32
            axis = -size * 0.43
            box.add(top, (width - top.width) / 2, axis - gap - top.down)
            box.add(bottom, (width - bottom.width) / 2, axis + gap + bottom.up)
            box.strokes.append(np.array([complex(0, axis), complex(width, axis)]))
            box.width = width + size * 0.15
            box.strokes = [s + size * 0.08 for s in box.strokes]
        elif name == "sqrt":
            inside = self._group(tokens, size)
            top, x = -inside.up - size * 0.25, size * 0.75
            box.add(inside, x + size * 0.1)
            end = x + inside.width + size * 0.15
            box.strokes.append(np.array([
                complex(0, -size * 0.4), complex(size * 0.2, -size * 0.5),
                complex(size * 0.42, inside.down + size * 0.05), complex(x, top), complex(end, top),
            ]))
            box.width, box.up = end + size * 0.1, -top
        elif name == "int":
            top = _bezier(0.76 - 1.32j, 0.72 - 1.62j, 0.5 - 1.68j, 0.44 - 1.2j)
            foot = _bezier(0.32 + 0.3j, 0.26 + 0.78j, 0.04 + 0.72j, 0.42j)
            box = Box(size * 0.95, size * 1.6, size * 0.7, [np.concatenate([top, foot]) * size])
            return box, (size * 0.8, size * 0.4)
        elif name == "lim":
            for char in "lim":
                box.add(self.char(char, size), box.width)
            if tokens and tokens[0] == "_":
                tokens.pop(0)
                under = self._group(tokens, size * 0.6)
                word, box = box, Box()
                width = max(word.width, under.width)
                box.add(word, (width - word.width) / 2)
                box.add(under, (width - under.width) / 2, size * 0.95)
            box.width += size * 0.3
        elif name in WORDS:
            for char in name:
                box.add(self.char(char, size), box.width)
        elif name == "theta":
            t = np.linspace(0, 2 * np.pi, 25)
            oval = 0.24 * np.cos(t) + 0.5j * np.sin(t)
            strokes = [(s - 0.15 * s.imag + 0.38 - 0.5j) * size for s in (oval, np.array([-0.24 + 0j, 0.24 + 0j]))]
            box = Box(size * 0.78, size, 0.0, strokes)
        elif name == "approx":
            t = np.linspace(0, 1, 17)
            wave = (0.75 * t - 0.09j * np.sin(2 * np.pi * t)) * size
            box = Box(size * 0.75, size, 0.0, [wave - 0.57j * size, wave - 0.29j * size])
        elif name == "'":
            box = Box(size * 0.34, size, 0.0, [np.array([0.3 - 1.08j, 0.16 - 0.74j]) * size])
        elif name == ",":
            box.width = size * 0.45
        elif name in ("[", "]") and token.startswith("\\"):  # tall brackets
            x0, x1 = (0.35, 0.1) if name == "[" else (0.0, 0.25)
            up, down = size * 1.4, size * 0.5
            xs = (x0, x1, x1, x0)
            box = Box(size * 0.45, up, down, [np.array([complex(x * size, y) for x, y in zip(xs, (-up, -up, down, down))])])
        elif name in SYMBOLS:
            font, key = SYMBOLS[name]
            box = self.char(key, size, font)
        elif token.startswith("\\"):
            raise ValueError(f"unknown symbol {token}")
        else:
            box = self.char(token, size, slant=0.18 if token.isalpha() else 0.0)
        if name in SPACED:
            wide = Box(box.width + size * 0.4)
            wide.add(box, size * 0.2)
            wide.width = box.width + size * 0.4
            box = wide
        return box, (box.width, box.width)


class Sheet:
    """A page to draw on, in mm from its top left corner."""

    def __init__(self) -> None:
        self.strokes: list[np.ndarray] = []
        self.writer = Writer()

    def write(self, x: float, y: float, text: str, size: float = 3.2, center: bool = False) -> float:
        """Write with the baseline at y, and return where the text ends."""
        box = self.writer.text(text, size)
        x -= box.width / 2 if center else 0
        self.strokes += [s + complex(x, y) for s in box.strokes]
        return x + box.width

    def line(self, *points: tuple[float, float]) -> None:
        self.strokes.append(np.array([complex(*p) for p in points]))

    def curve(self, f, start: float, stop: float, steps: int = 60) -> None:
        self.line(*(f(t) for t in np.linspace(start, stop, steps)))

    def arrow(self, a: tuple[float, float], b: tuple[float, float], head: float = 2.0) -> None:
        tail, tip = complex(*a), complex(*b)
        back = (tail - tip) / abs(tail - tip) * head
        wings = [tip + back * cmath.exp(1j * s * 0.45) for s in (1, -1)]
        self.strokes += [np.array([tail, tip]), np.array([wings[0], tip, wings[1]])]

    def dashed(self, a: tuple[float, float], b: tuple[float, float], dash: float = 1.5) -> None:
        start, end = complex(*a), complex(*b)
        count = max(1, round(abs(end - start) / dash / 2))
        step = (end - start) / (count * 2 - 1) if count > 1 else end - start
        self.strokes += [np.array([start + 2 * i * step, start + (2 * i + 1) * step]) for i in range(count)]

    def box(self, x0: float, y0: float, x1: float, y1: float) -> None:
        self.line((x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0))

    def heading(self, y: float, text: str) -> None:
        end = self.write(MARGIN, y, text, 3.8)
        self.line((MARGIN, y + 1.8), (end, y + 1.8))

    def title(self, text: str) -> None:
        self.write(WIDTH / 2, MARGIN + 7, text, 5.6, center=True)
        self.line((MARGIN, MARGIN + 11), (WIDTH - MARGIN, MARGIN + 11))

    def save(self, path: Path) -> None:
        points = np.concatenate(self.strokes)
        inside = (points.real >= MARGIN - 0.5) & (points.real <= WIDTH - MARGIN + 0.5)
        inside &= (points.imag >= MARGIN - 0.5) & (points.imag <= HEIGHT - MARGIN + 0.5)
        if not inside.all():
            raise ValueError(f"{path.name} goes into the margin near {points[~inside][0]:.1f}")
        lines = "\n".join(
            '<polyline points="' + " ".join(f"{p.real:.2f},{p.imag:.2f}" for p in s) + '"/>' for s in self.strokes
        )
        path.write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}mm" height="{HEIGHT}mm" '
            f'viewBox="0 0 {WIDTH} {HEIGHT}" fill="none" stroke="#124" stroke-width="0.4" '
            f'stroke-linecap="round" stroke-linejoin="round">\n{lines}\n</svg>\n',
            encoding="utf-8",
        )


def calculus() -> Sheet:
    s = Sheet()
    s.title("Calculus Notes")

    s.heading(32, "1. The derivative")
    s.write(15, 41, "Slope of the tangent line:")
    s.write(15, 53, r"$f'(x) = \lim_{h \to 0} \frac{f(x+h) - f(x)}{h}$", 3.6)

    # A curve and its tangent.
    ox, oy = 92.0, 62.0
    s.arrow((ox - 2, oy), (ox + 34, oy))
    s.arrow((ox, oy + 2), (ox, oy - 31))
    f = lambda t: 4 + 0.022 * t * t
    s.curve(lambda t: (ox + t, oy - f(t)), 1, 32)
    t0, slope = 18.0, 0.044 * 18
    s.line(*((ox + t, oy - f(t0) - slope * (t - t0)) for t in (8, 31)))
    s.curve(lambda a: (ox + t0 + 0.8 * math.cos(a), oy - f(t0) + 0.8 * math.sin(a)), 0, 2 * math.pi, 14)
    s.dashed((ox + t0, oy - f(t0) + 1.5), (ox + t0, oy))
    s.write(ox + t0, oy + 4.5, "$x$", 2.8, center=True)
    s.write(ox + 19, oy - 28, "$y = f(x)$", 2.8, center=True)

    s.heading(75, "2. Rules")
    for x, y, name, rule in [
        (15, 85, "Power", r"\frac{d}{dx} x^n = n x^{n-1}"),
        (15, 96, "Product", r"(uv)' = u'v + uv'"),
        (65, 85, "Quotient", r"(u/v)' = \frac{u'v - uv'}{v^2}"),
        (15, 105, "Chain", r"(f(g(x)))' = f'(g(x)) \, g'(x)"),
    ]:
        end = s.write(x, y, name + ":", 2.8)
        s.write(end + 2, y, f"${rule}$", 2.8)

    s.heading(115, "3. The integral")
    s.write(15, 124, "Area under the curve:")
    s.write(15, 136, r"$\int_a^b f(x) \, dx = F(b) - F(a)$", 3.6)
    s.write(15, 146, "where $F'(x) = f(x)$")

    # The area under a curve, hatched.
    ox, oy = 86.0, 146.0
    g = lambda t: 11 + 5 * math.sin(t / 6) + 0.18 * t
    s.arrow((ox - 2, oy), (ox + 40, oy))
    s.arrow((ox, oy + 2), (ox, oy - 27))
    s.curve(lambda t: (ox + t, oy - g(t)), 2, 37)
    a, b = 7.0, 31.0
    for t, label in ((a, "a"), (b, "b")):
        s.line((ox + t, oy), (ox + t, oy - g(t)))
        s.write(ox + t, oy + 4.5, f"${label}$", 2.8, center=True)
    for c in np.arange(a - 20, b, 2.4):  # 45 degree lines, kept inside the area
        ts = [t for t in np.linspace(a, b, 400) if 0 <= t - c <= g(t)]
        if len(ts) > 8:
            s.line((ox + ts[0], oy - (ts[0] - c)), (ox + ts[-1], oy - (ts[-1] - c)))

    s.heading(162, "4. Example")
    s.write(15, 174, r"$\int_0^2 (3x^2 + 1) \, dx = \[ x^3 + x \]_0^2$", 3.6)
    s.write(15, 186, r"$= (8 + 2) - (0 + 0) = 10$", 3.6)
    s.write(15, 198, "Check: $\\frac{d}{dx}(x^3 + x) = 3x^2 + 1$", 3.2)
    return s


def physics() -> Sheet:
    s = Sheet()
    s.title("Physics: Forces & Motion")
    g = 9.8

    # Problem 1: a block sliding down a rough slope.
    s.heading(32, "1. Block on a ramp")
    s.write(15, 40, r"A 2 kg block slides down a 30$\deg$ ramp with $\mu = 0.20$.", 2.6)
    s.write(15, 46, "Find its acceleration.", 2.6)

    angle = math.radians(30)
    x0, y0, run = 17.0, 91.0, 56.0
    corner = complex(x0, y0)
    along, normal = cmath.exp(-1j * angle), cmath.exp(-1j * (angle + math.pi / 2))
    s.line((x0, y0), (x0 + run, y0), (x0 + run, y0 - run * math.tan(angle)), (x0, y0))
    s.curve(lambda a: (x0 + 11 * math.cos(a), y0 - 11 * math.sin(a)), 0, angle, 12)
    s.write(x0 + 13, y0 - 2, r"$\theta$", 2.8)

    def at(u: float, v: float) -> tuple[float, float]:
        p = corner + u * along + v * normal
        return p.real, p.imag

    s.line(at(28, 0), at(28, 9), at(41, 9), at(41, 0))
    middle = at(34.5, 4.5)
    s.arrow(at(34.5, 9), at(34.5, 23))
    s.write(at(34.5, 25)[0] - 5, at(34.5, 25)[1] + 2, "$N$", 3)
    s.arrow(at(41, 4.5), at(53, 4.5))
    s.write(at(53, 6)[0] - 1, at(53, 6)[1] - 2, "$f$", 3)
    s.arrow(middle, (middle[0], middle[1] + 17))
    s.write(middle[0] + 1.5, middle[1] + 15, "$mg$", 3)

    a = g * (math.sin(angle) - 0.20 * math.cos(angle))
    x = 81
    s.write(x, 58, r"$N = mg \cos\theta$")
    s.write(x, 66, r"$f = \mu N$")
    s.write(x, 74, r"$ma = mg \sin\theta - f$")
    s.write(x, 82, r"$a = g(\sin\theta - \mu \cos\theta)$", 2.9)
    end = s.write(x + 2, 92, rf"$a \approx {a:.1f}$ m/s$\,$", 3.2)
    s.write(end - 1.2, 90.2, "2", 2)
    s.box(x - 1, 86.5, end + 2, 94.5)

    # Problem 2: a ball thrown over level ground.
    s.heading(110, "2. Projectile")
    s.write(15, 118, r"A ball is kicked at 20 m/s, 40$\deg$ above the ground.", 2.6)
    s.write(15, 124, "Find its time in the air, height and range.", 2.6)

    v, launch = 20.0, math.radians(40)
    time = 2 * v * math.sin(launch) / g
    top = (v * math.sin(launch)) ** 2 / (2 * g)
    reach = v**2 * math.sin(2 * launch) / g
    ox, oy, k = 20.0, 158.0, 90 / reach  # drawn to scale
    s.arrow((ox - 3, oy), (ox + 101, oy))
    s.arrow((ox, oy + 3), (ox, oy - 28))
    path = lambda t: (ox + k * v * math.cos(launch) * t, oy - k * (v * math.sin(launch) * t - g * t * t / 2))
    s.curve(path, 0, time)
    s.arrow((ox, oy), (ox + 17 * math.cos(launch), oy - 17 * math.sin(launch)))
    s.write(ox + 4, oy - 14, "$v_0$", 3)
    s.curve(lambda a: (ox + 8 * math.cos(a), oy - 8 * math.sin(a)), 0, launch, 12)
    s.write(ox + 9.5, oy - 1.5, r"$\theta$", 2.6)
    s.dashed((ox + 45, oy), (ox + 45, oy - k * top))
    s.write(ox + 47, oy - 8, "$H$", 3)
    s.arrow((ox + 42, oy + 4.5), (ox, oy + 4.5))
    s.arrow((ox + 48, oy + 4.5), (ox + 90, oy + 4.5))
    s.write(ox + 45, oy + 6, "$R$", 3, center=True)

    for i, (formula, value, unit) in enumerate([
        (r"t = \frac{2 v_0 \sin\theta}{g}", time, "s"),
        (r"H = \frac{v_0^2 \sin^2\theta}{2g}", top, "m"),
        (r"R = \frac{v_0^2 \sin 2\theta}{g}", reach, "m"),
    ]):
        x = 15 + 38.5 * i
        s.write(x, 178, f"${formula}$", 3.1)
        digits = 3 - len(str(int(value)))  # three figures
        end = s.write(x + 1.5, 192, rf"$\approx {value:.{digits}f}$ {unit}", 3.2)
        s.box(x - 0.5, 186.5, end + 2, 194.5)
    return s


if __name__ == "__main__":
    folder = Path(__file__).parent
    for name, sheet in (("calculus", calculus()), ("physics", physics())):
        sheet.save(folder / f"{name}.svg")
        print(folder / f"{name}.svg")
