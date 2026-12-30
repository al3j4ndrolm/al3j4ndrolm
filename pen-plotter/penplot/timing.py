"""How long a G-code file takes, planned the way Klipper plans it (klippy/toolhead.py)."""

from __future__ import annotations

import math
from collections.abc import Iterable

# Limits in a stock Neptune 4 printer.cfg, which G-code can't exceed.
MAX_SPEED, MAX_ACCELERATION = 500.0, 5000.0
MAX_Z_SPEED, MAX_Z_ACCELERATION = 20.0, 100.0
ACCEL_TO_DECEL = 2500.0
CORNER_SPEED = 9.0  # square_corner_velocity


class _Move:
    __slots__ = ("way", "length", "accel", "cruise", "start", "smoothed", "gain", "smooth_gain")

    def __init__(self, way: tuple[float, float, float], speed: float, accel: float):
        self.length = math.hypot(*way)
        self.way = tuple(w / self.length for w in way)
        speed, accel = min(speed, MAX_SPEED), min(accel, MAX_ACCELERATION)
        smooth = min(accel, ACCEL_TO_DECEL)
        rise = abs(self.way[2])
        if rise:
            speed, accel = min(speed, MAX_Z_SPEED / rise), min(accel, MAX_Z_ACCELERATION / rise)
        self.accel = accel
        # Speeds are squared, as the planner compares energies. The `smooth` ones use less
        # acceleration, which is how Klipper avoids tiny bursts of speed.
        self.cruise = speed**2
        self.gain = 2 * self.length * accel
        self.smooth_gain = min(self.gain, 2 * self.length * smooth)
        self.start = self.smoothed = 0.0


def _join(before: _Move, move: _Move) -> None:
    """The highest speed at the corner between two moves."""
    cos = -sum(a * b for a, b in zip(before.way, move.way))
    if cos > 0.999999:
        return
    cos = max(cos, -0.999999)
    sin_half = math.sqrt(0.5 * (1 - cos))
    ratio = sin_half / (1 - sin_half)
    tan_half = sin_half / math.sqrt(0.5 * (1 + cos))
    deviation = CORNER_SPEED**2 * (math.sqrt(2) - 1)
    move.start = min(
        ratio * deviation,
        0.5 * move.length * tan_half * move.accel, 0.5 * before.length * tan_half * before.accel,
        move.cruise, before.cruise, before.start + before.gain,
    )
    move.smoothed = min(move.start, before.smoothed + before.smooth_gain)


def _seconds(move: _Move, start: float, cruise: float, end: float) -> float:
    a, c, b = math.sqrt(start), math.sqrt(cruise), math.sqrt(end)
    speeding, braking = (cruise - start) / (2 * move.accel), (cruise - end) / (2 * move.accel)
    return (c - a) / move.accel + (c - b) / move.accel + max(0.0, move.length - speeding - braking) / c


def _plan(moves: list[_Move]) -> float:
    for before, move in zip(moves, moves[1:]):
        _join(before, move)
    total = end = smoothed_end = peak = 0.0
    waiting: list[tuple[_Move, float, float]] = []
    for move in reversed(moves):
        reachable, smoothed_reachable = end + move.gain, smoothed_end + move.smooth_gain
        start, smoothed = min(move.start, reachable), min(move.smoothed, smoothed_reachable)
        if smoothed < smoothed_reachable:  # it can speed up here
            if smoothed + move.smooth_gain > smoothed_end or waiting:
                peak = min(move.cruise, (smoothed + smoothed_reachable) / 2)
                top = peak
                for other, a, b in reversed(waiting):
                    top = min(top, a)
                    total += _seconds(other, min(a, top), top, min(b, top))
                waiting.clear()
            cruise = min((start + reachable) / 2, move.cruise, peak)
            total += _seconds(move, min(start, cruise), cruise, min(end, cruise))
        else:
            waiting.append((move, start, end))
        end, smoothed_end = start, smoothed
    return total


def plot_seconds(gcode: str | Iterable[str]) -> float:
    """The time from the first move that starts from a known place."""
    at: dict[str, float] = {}
    speed, accel = 25.0, 1500.0
    moves: list[_Move] = []
    for line in gcode.splitlines() if isinstance(gcode, str) else gcode:
        words = line.split(";")[0].split()
        if not words:
            continue
        values = {w[0]: float(w[1:]) for w in words[1:] if w[0] in "XYZFS" and w[1:]} if words[0] in ("G0", "G1", "M204") else {}
        if words[0] == "M204":
            accel = values.get("S", accel)
        if words[0] not in ("G0", "G1"):
            continue
        speed = values.get("F", speed * 60) / 60
        way = tuple(values.get(k, at.get(k, 0.0)) - at.get(k, values.get(k, 0.0)) for k in "XYZ")
        at.update({k: v for k, v in values.items() if k in "XYZ"})
        if math.hypot(*way) > 1e-9:
            moves.append(_Move(way, speed, accel))
    return _plan(moves)
