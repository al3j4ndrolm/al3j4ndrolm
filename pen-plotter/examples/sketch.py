"""Draw 3D models the way an engineer's notebook would: ink outlines and hatched shadows.

A model is a list of surface patches. They are rendered to small images of depth, surface
and light, which are only used to decide where pen strokes go: outlines and edges where
nothing hides them, and hatching that gets denser where it is darker.
"""

from __future__ import annotations

import math
import random
from collections import defaultdict
from dataclasses import dataclass, field

import numpy as np
import shapely
from scipy.ndimage import gaussian_filter, maximum_filter

Stroke = np.ndarray  # complex page coordinates in mm, y down


def vec(*xyz: float) -> np.ndarray:
    return np.array(xyz, dtype=float)


def unit(v: np.ndarray) -> np.ndarray:
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def frame(axis: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Two directions square to an axis, and the axis itself."""
    w = unit(np.asarray(axis, float))
    u = unit(np.cross(vec(0, 0, 1) if abs(w[2]) < 0.9 else vec(1, 0, 0), w))
    return u, np.cross(w, u), w


# ---------------------------------------------------------------- the model


@dataclass
class Patch:
    points: np.ndarray  # a grid, (rows, columns, 3)
    normals: np.ndarray
    shade: float = 1.0  # below 1 for darker materials
    contour: str = ""  # "rows" or "columns": hatch along these grid lines
    contour_gap: float = 0.8  # mm between them on the page
    slack: float = 0.0008  # how far behind something, for its distance, an outline still shows
    part: int = 0  # parts don't throw shadows on each other, for exploded views


@dataclass
class Model:
    patches: list[Patch] = field(default_factory=list)
    edges: list[np.ndarray] = field(default_factory=list)
    details: list[np.ndarray] = field(default_factory=list)  # thin broken lines, like wood grain
    rng: random.Random = field(default_factory=lambda: random.Random(7))

    def surface(self, points: np.ndarray, normals: np.ndarray | None = None, flip: bool = False, **look) -> None:
        if normals is None:
            du, dv = np.gradient(points, axis=0), np.gradient(points, axis=1)
            normals = unit(np.cross(du, dv))
        self.patches.append(Patch(points, -normals if flip else normals, **look))

    def box(self, center, size, x=(1, 0, 0), z=(0, 0, 1), shade: float = 0.92, grain: bool = True) -> None:
        """A timber. `x` is its long direction."""
        ex = unit(vec(*x))
        ey = unit(np.cross(vec(*z), ex))
        axes = [ex, ey, np.cross(ex, ey)]
        half = [a * s / 2 for a, s in zip(axes, size)]
        c = np.asarray(center, float)
        for i in range(3):
            j, k = (i + 1) % 3, (i + 2) % 3
            for sign in (1, -1):
                n = axes[i] * sign
                grid = np.array([[c + sign * half[i] + a * half[j] + b * half[k] for b in (-1, 1)] for a in (-1, 1)])
                self.surface(grid, np.broadcast_to(n, grid.shape), shade=shade)
                if grain and i:
                    self._grain(c + sign * half[i], half[0], half[3 - i], size[0])
            for a in (-1, 1):
                for b in (-1, 1):
                    mid = c + a * half[j] + b * half[k]
                    self.edges.append(np.linspace(mid - half[i], mid + half[i], 40))

    def _grain(self, middle: np.ndarray, along: np.ndarray, across: np.ndarray, length: float) -> None:
        rng = self.rng
        for _ in range(max(2, round(2.2 * np.linalg.norm(across) / 0.09))):
            start, span = rng.uniform(-1, 0.7), rng.uniform(0.15, 0.6)
            t = np.linspace(start, min(start + span, 0.98), 24)
            y = rng.uniform(-0.85, 0.85) + 0.07 * np.sin(t * length * rng.uniform(1, 3) + rng.uniform(0, 6))
            self.details.append(middle + t[:, None] * along + np.clip(y, -0.95, 0.95)[:, None] * across)

    def cylinder(self, a, b, radius: float, end_radius: float | None = None, caps=(True, True), hole: float = 0.0,
                 shade: float = 0.92, steps: int = 48, contour_gap: float = 0.8) -> None:
        a, b = np.asarray(a, float), np.asarray(b, float)
        r1 = radius if end_radius is None else end_radius
        u, v, w = frame(b - a)
        t = np.linspace(0, 2 * np.pi, steps + 1)[:, None]
        ring = np.cos(t) * u + np.sin(t) * v
        rows = np.linspace(0, 1, max(2, round(np.linalg.norm(b - a) / 0.12)))
        points = np.array([a + s * (b - a) + (radius + s * (r1 - radius)) * ring for s in rows])
        slope = (radius - r1) / np.linalg.norm(b - a)
        self.surface(points, np.broadcast_to(unit(ring + slope * w), points.shape), shade=shade,
                     contour="rows", contour_gap=contour_gap)
        for end, r, n, cap in ((a, radius, -w, caps[0]), (b, r1, w, caps[1])):
            self.edges.append(end + r * ring)
            if cap:
                disc = np.array([end + r * ring, end + hole * ring])
                self.surface(disc, np.broadcast_to(n, disc.shape), shade=shade)
                if hole:
                    self.edges.append(end + hole * ring)

    def tube(self, path: np.ndarray, radius: float, shade: float = 0.9, twist: float = 0.0, contour: bool = False) -> None:
        """A rope, rod or rail along a path. `twist` is the length of a rope's lay."""
        tangent = unit(np.gradient(path, axis=0))
        u = [frame(tangent[0])[0]]
        for t in tangent[1:]:  # carry the frame along, so the tube doesn't spin
            u.append(unit(u[-1] - np.dot(u[-1], t) * t))
        u = np.array(u)
        v = np.cross(tangent, u)
        a = np.linspace(0, 2 * np.pi, 13)[None, :, None]
        ring = np.cos(a) * u[:, None] + np.sin(a) * v[:, None]
        self.surface(path[:, None] + radius * ring, ring, shade=shade, contour="rows" if contour else "", contour_gap=0.7, slack=0.004)
        if twist:
            length = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
            for start in np.arange(0, length[-1], twist):
                s = np.linspace(start, start + twist * 1.6, 10)
                s = s[s < length[-1]]
                for phase in (0, np.pi):
                    if len(s) < 4:
                        continue
                    k = np.array([[np.interp(s, length, q[:, i]) for i in range(3)] for q in (path, u, v)])
                    ang = phase + (s - start) / (twist * 1.6) * np.pi
                    self.edges.append((k[0] + radius * 1.02 * (np.cos(ang) * k[1] + np.sin(ang) * k[2])).T)

    def ring(self, center, axis, radius: float, thickness: float, **look) -> None:
        u, v, _ = frame(vec(*axis))
        t = np.linspace(0, 2 * np.pi, 97)[:, None]
        self.tube(np.asarray(center, float) + radius * (np.cos(t) * u + np.sin(t) * v), thickness, **look)

    def wheel(self, center, axis, outline: np.ndarray, width: float, bore: float, shade: float = 0.9,
              corner: float = 0.5) -> None:
        """A flat wheel from an outline of (angle, radius) points, such as a gear's teeth."""
        u, v, w = frame(vec(*axis))
        c = np.asarray(center, float)
        angle, radius = outline[:, 0:1], outline[:, 1:2]
        ring = np.cos(angle) * u + np.sin(angle) * v
        rim, inner = radius * ring, bore * ring
        for sign in (1, -1):
            side = c + sign * w * width / 2
            face = np.array([side + rim, side + inner])
            self.surface(face, np.broadcast_to(sign * w, face.shape), shade=shade)
            self.edges += [side + rim, side + inner]
        for loop, facing in ((rim, 1), (inner, -1)):
            step = np.diff(loop, axis=0)
            normal = facing * unit(np.cross(step, w))
            for i in range(len(step)):
                quad = np.array([[c + loop[i + e] + s * w * width / 2 for s in (-1, 1)] for e in (0, 1)])
                self.surface(quad, np.broadcast_to(normal[i], quad.shape), shade=shade)
            if facing == 1:  # the lines across the rim, where it turns sharply
                for i in range(len(loop) - 1):
                    if np.dot(normal[i - 1], normal[i]) < math.cos(corner):
                        self.edges.append(np.linspace(c + loop[i] - w * width / 2, c + loop[i] + w * width / 2, 12))


def gear_outline(teeth: int, radius: float) -> np.ndarray:
    """Rounded wooden teeth on a pitch circle, as (angle, radius) points.

    The first gap is at angle 0. Gears mesh if their radii are in proportion to their teeth.
    """
    module = 2 * radius / teeth
    half = ((0.29, -1.25), (0.265, -0.7), (0.225, 0.0), (0.165, 0.6), (0.115, 0.9), (0.05, 1.0))
    tooth = [(0.5 - w, h) for w, h in half] + [(0.5 + w, h) for w, h in reversed(half)]
    points = [((i + f) * 2 * math.pi / teeth, radius + h * module) for i in range(teeth) for f, h in tooth]
    points = [(0.0, points[0][1]), *points, (2 * math.pi, points[0][1])]
    return np.array(points)


def bearing(axis, direction) -> float:
    """The angle that `Model.wheel` uses for a direction square to its axis."""
    u, v, _ = frame(vec(*axis))
    return math.atan2(np.dot(direction, v), np.dot(direction, u))


# ---------------------------------------------------------------- rendering


class View:
    """A camera whose picture is placed on the page, `scale` mm per unit at the target."""

    def __init__(self, eye, target, scale: float, at: tuple[float, float]):
        self.eye, self.target = np.asarray(eye, float), np.asarray(target, float)
        forward = self.target - self.eye
        self.distance = float(np.linalg.norm(forward))
        self.forward = forward / self.distance
        self.right = unit(np.cross(self.forward, vec(0, 0, 1)))
        self.up = np.cross(self.right, self.forward)
        self.focal, self.at = scale * self.distance, at

    def project(self, points: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        d = points - self.eye
        depth = d @ self.forward
        return self.at[0] + self.focal * (d @ self.right) / depth, self.at[1] - self.focal * (d @ self.up) / depth, 1 / depth

    def unproject(self, x: np.ndarray, y: np.ndarray, near: np.ndarray) -> np.ndarray:
        ray = ((x - self.at[0]) / self.focal)[..., None] * self.right - ((y - self.at[1]) / self.focal)[..., None] * self.up
        return self.eye + (ray + self.forward) / near[..., None]


def _raster(shape: tuple[int, int], x: np.ndarray, y: np.ndarray, near: np.ndarray, values: np.ndarray | None,
            triangles: np.ndarray, ids: np.ndarray):
    """Fill triangles into images of nearness, patch number and interpolated values."""
    depth, owner = np.zeros(shape), np.full(shape, -1, dtype=int)
    image = None if values is None else np.zeros((*shape, values.shape[1]))
    px, py = x[triangles], y[triangles]
    x0 = np.clip(np.ceil(px.min(1)), 0, shape[1]).astype(int)
    x1 = np.clip(np.floor(px.max(1)) + 1, 0, shape[1]).astype(int)
    y0 = np.clip(np.ceil(py.min(1)), 0, shape[0]).astype(int)
    y1 = np.clip(np.floor(py.max(1)) + 1, 0, shape[0]).astype(int)
    area = (px[:, 1] - px[:, 0]) * (py[:, 2] - py[:, 0]) - (px[:, 2] - px[:, 0]) * (py[:, 1] - py[:, 0])
    for i in np.flatnonzero((x1 > x0) & (y1 > y0) & (np.abs(area) > 1e-9)):
        gx, gy = np.arange(x0[i], x1[i]), np.arange(y0[i], y1[i])[:, None]
        ax, bx, cx = px[i]
        ay, by, cy = py[i]
        wb = ((gx - ax) * (cy - ay) - (cx - ax) * (gy - ay)) / area[i]
        wc = ((bx - ax) * (gy - ay) - (gx - ax) * (by - ay)) / area[i]
        wa = 1 - wb - wc
        t = triangles[i]
        z = wa * near[t[0]] + wb * near[t[1]] + wc * near[t[2]]
        window = (slice(y0[i], y1[i]), slice(x0[i], x1[i]))
        hit = (wa >= -1e-6) & (wb >= -1e-6) & (wc >= -1e-6) & (z > depth[window])
        if hit.any():
            depth[window][hit] = z[hit]
            owner[window][hit] = ids[i]
            if image is not None:
                blend = wa[..., None] * values[t[0]] + wb[..., None] * values[t[1]] + wc[..., None] * values[t[2]]
                image[window][hit] = blend[hit]
    return depth, owner, image


class Drawing:
    """Pen strokes, with the small irregularities of a careful hand."""

    def __init__(self, seed: int = 3):
        self.strokes: list[Stroke] = []
        self.notes: list[tuple[int, int, str]] = []  # the strokes that are lettering, and what they say
        self.rng = random.Random(seed)

    def _shaky(self, line: Stroke, amount: float) -> Stroke:
        """Resample a line and let it wander smoothly by about `amount` mm."""
        steps = np.abs(np.diff(line))
        s = np.concatenate([[0], np.cumsum(steps)])
        if s[-1] < 0.05:
            return line
        n = max(2, int(s[-1] / 0.4) + 1, min(len(line), 21))
        t = np.linspace(0, s[-1], n)
        # Keep corners: add the original points back in.
        t = np.unique(np.concatenate([t, s])) if len(line) < 12 else t
        out = np.interp(t, s, line.real) + 1j * np.interp(t, s, line.imag)
        shift = np.zeros(len(t), complex)
        for period, size in ((23, 1.0), (9, 0.55), (4, 0.2)):
            for axis in (1, 1j):
                shift += axis * size * np.sin(2 * np.pi * t / period + self.rng.uniform(0, 6.3))
        return out + shift * amount * 0.6 * min(1.0, s[-1] / 6)

    def line(self, line: Stroke, shake: float = 0.12, twice: float = 0.0, overshoot: float = 0.0) -> None:
        """Ink a line. `twice` is the chance of going over it again, as in a sketch."""
        line = np.asarray(line, complex)
        if len(line) < 2:
            return
        if overshoot:
            a, b = line[1] - line[0], line[-1] - line[-2]
            grow = [overshoot * self.rng.random() for _ in range(2)]
            line = np.concatenate([[line[0] - a / max(abs(a), 1e-9) * grow[0]], line, [line[-1] + b / max(abs(b), 1e-9) * grow[1]]])
        self.strokes.append(self._shaky(line, shake))
        if self.rng.random() < twice:
            self.strokes.append(self._shaky(line, shake * 1.6)[::-1])

    # Plain figures, for diagrams.

    def segment(self, a: complex, b: complex, **ink) -> None:
        self.line(np.array([a, b]), **{"overshoot": 0.5, **ink})

    def arc(self, center: complex, radius: float, start: float = 0, stop: float = 2 * math.pi, **ink) -> None:
        extra = 0.12 if abs(stop - start) > 6.2 else 0  # a drawn circle overlaps its start
        t = np.linspace(start, stop + extra, max(20, int(radius * abs(stop - start) / 0.5)))
        self.line(center + radius * np.exp(-1j * t), **ink)

    def dashes(self, a: complex, b: complex, dash: float = 1.3) -> None:
        n = max(1, int(abs(b - a) / dash / 1.8))
        for i in range(n):
            self.line(np.array([a + (b - a) * i / n, a + (b - a) * (i + 0.55) / n]), shake=0.05)

    def arrow(self, a: complex, b: complex, head: float = 1.7) -> None:
        self.segment(a, b, overshoot=0)
        back = (a - b) / abs(a - b) * head
        self.line(np.array([b + back * np.exp(0.42j), b, b + back * np.exp(-0.42j)]), shake=0.04)

    def hatch(self, inside, bounds: tuple[float, float, float, float], gap: float = 0.8, angle: float = 48) -> None:
        """Hatch wherever `inside(x, y)` is true."""
        first = len(self.strokes)
        x0, y0, x1, y1 = bounds
        d = np.exp(1j * math.radians(angle))
        middle, reach = complex(x0 + x1, y0 + y1) / 2, abs(complex(x1 - x0, y1 - y0)) / 2
        for k in np.arange(-reach, reach, gap):
            p = middle + 1j * d * (k + self.rng.uniform(-0.12, 0.12) * gap) + d * np.arange(-reach, reach, 0.15)
            self._runs(p, np.array([inside(q.real, q.imag) for q in p]), 0.5, None)
        self._zigzag(first, gap, lambda way: all(inside(q.real, q.imag) for q in way))

    def _zigzag(self, first: int, gap: float, clear) -> None:
        """Join the hatching drawn since stroke number `first`, where one line ends beside the next
        and `clear` says that the way between them stays inside the shaded area.

        Lifting the pen takes longer than drawing, so this makes a drawing much faster.
        """
        loose = self.strokes[first:]
        tree = shapely.STRtree([_as_line(s) for s in loose])

        def free_way(a: complex, b: complex) -> bool:
            inner = a + (b - a) * np.array([0.05, 0.95])  # without the ends, which touch the lines it joins
            return clear(np.linspace(a, b, 9)) and not len(tree.query(_as_line(inner), predicate="intersects"))

        del self.strokes[first:]
        ends = np.array([(s[0], s[-1]) for s in loose]).reshape(-1, 2)
        free = np.abs(ends[:, 1] - ends[:, 0]) > 1.4  # joining short lines would make a scribble
        self.strokes += [s for s, long in zip(loose, free) if not long]
        for i in range(len(loose)):
            if not free[i]:
                continue
            free[i] = False
            chain = [loose[i]]
            while free.any():
                away = np.where(free[:, None], np.abs(ends - chain[-1][-1]), np.inf)
                near = [np.unravel_index(n, away.shape) for n in np.argsort(away, axis=None)[:4]]
                here = chain[-1][-1]
                k, end = next(((k, end) for k, end in near if away[k, end] <= 1.6 * gap
                               and free_way(here, ends[k, end])), (None, None))
                if k is None:
                    break
                free[k] = False
                chain.append(loose[k][::-1] if end else loose[k])
            self.strokes.append(np.concatenate(chain))

    def _runs(self, points: Stroke, on: np.ndarray, shortest: float, longest: float | None, shake: float = 0.09) -> None:
        """Draw the parts of a line where `on` is true, lifting the pen now and then."""
        edges = np.flatnonzero(np.diff(np.concatenate([[0], on.astype(int), [0]])))
        for start, stop in edges.reshape(-1, 2):
            run = points[start:stop]
            s = np.concatenate([[0], np.cumsum(np.abs(np.diff(run)))])
            at = 0.0
            while s[-1] - at > shortest:
                length = s[-1] - at if longest is None else min(s[-1] - at, longest * self.rng.uniform(0.6, 1.4))
                piece = run[(s >= at) & (s <= at + length)]
                if len(piece) > 1:
                    self.line(piece, shake=shake)
                at += length + self.rng.uniform(0.3, 0.9)

    # The 3D part.

    def model(self, model: Model, view: View, box: tuple[float, float, float, float], light=(-0.55, -0.85, 1.35),
              ground: float | None = None, detail: float = 1.0, resolution: float = 7.0) -> None:
        """Draw a model inside `box` on the page. `ground` is the height its shadow falls at."""
        patches = list(model.patches)
        if ground is not None:
            all_points = np.concatenate([p.points.reshape(-1, 3) for p in patches])
            mid, reach = all_points.mean(0), np.ptp(all_points[:, :2]) * 1.5
            grid = np.array([[vec(mid[0] + a * reach, mid[1] + b * reach, ground) for b in (-1, 1)] for a in (-1, 1)])
            patches.append(Patch(grid, np.broadcast_to(vec(0, 0, 1), grid.shape)))
        floor = len(patches) - 1 if ground is not None else -2

        points, normals, triangles, ids, base = [], [], [], [], 0
        for i, p in enumerate(patches):
            rows, cols = p.points.shape[:2]
            n = np.arange(rows * cols).reshape(rows, cols) + base
            quads = np.stack([n[:-1, :-1], n[1:, :-1], n[1:, 1:], n[:-1, 1:]], -1).reshape(-1, 4)
            triangles += [quads[:, [0, 1, 2]], quads[:, [0, 2, 3]]]
            ids.append(np.full(len(quads) * 2, i))
            points.append(p.points.reshape(-1, 3))
            normals.append(np.asarray(p.normals).reshape(-1, 3))
            base += rows * cols
        points, normals = np.concatenate(points), np.concatenate(normals)
        triangles, ids = np.concatenate(triangles), np.concatenate(ids)

        x, y, near = view.project(points)
        shape = (int((box[3] - box[1]) * resolution), int((box[2] - box[0]) * resolution))
        self._to_pixel = lambda px, py: ((px - box[0]) * resolution, (py - box[1]) * resolution)
        gx, gy = self._to_pixel(x, y)
        depth, owner, normal = _raster(shape, gx, gy, near, normals, triangles, ids)

        # Light: how squarely each spot faces it, whether something blocks it, and corners.
        toward = unit(np.asarray(light, float))
        py, px = np.mgrid[0 : shape[0], 0 : shape[1]]
        seen = owner >= 0
        world = view.unproject(px / resolution + box[0], py / resolution + box[1], np.where(seen, depth, 1.0))
        to_eye = unit(view.eye - world)
        normal = unit(normal)
        normal = np.where((normal * to_eye).sum(-1, keepdims=True) < 0, -normal, normal)
        facing = np.clip(normal @ toward, 0, 1)
        part = np.array([p.part for p in patches])
        lit = np.ones(shape)
        for k in np.unique(part):  # the ground belongs to part 0
            mine = seen & (part[owner] == k)
            casts = triangles[(ids != floor) & (part[ids] == k)]
            if mine.any() and len(casts):
                lit[mine] = self._lit(points, casts, (world + normal * 0.03)[mine], toward)
        distance = np.where(seen, 1 / np.maximum(depth, 1e-9), np.nan)
        # Parts of an exploded view float, so nothing is dark for being close behind another.
        corner = 0 if part.any() else self._corners(distance, seen, resolution)
        shade = np.array([p.shade for p in patches])[owner]
        tone = np.where(seen, shade * (0.27 + 0.10 * normal[..., 2] + 0.98 * facing * lit) * (1 - 0.5 * corner), 1.0)
        # Uneven light, so that hatching trails off instead of filling each face to its edge.
        soft = gaussian_filter(np.random.default_rng(self.rng.randrange(10**6)).normal(size=shape), resolution * 4)
        tone = np.where(seen, tone + 0.075 * soft / max(soft.std(), 1e-9), 1.0)
        on_floor = owner == floor
        # The ground only shows shadow, fading out towards the edges of the picture.
        edge = np.minimum(np.minimum(px, shape[1] - px), np.minimum(py, shape[0] - py)) / resolution
        fade = np.clip((edge - 2 + 2 * soft / max(soft.std(), 1e-9)) / 14, 0, 1)
        tone = np.where(on_floor, 1 - 0.62 * (1 - lit) * fade, tone)
        tone = gaussian_filter(tone, 0.5)

        def look(line: Stroke, image: np.ndarray, outside: float) -> np.ndarray:
            ix, iy = self._to_pixel(line.real, line.imag)
            ix, iy = np.rint(ix).astype(int), np.rint(iy).astype(int)
            good = (ix >= 0) & (iy >= 0) & (ix < shape[1]) & (iy < shape[0])
            return np.where(good, image[np.clip(iy, 0, shape[0] - 1), np.clip(ix, 0, shape[1] - 1)], outside)

        # Outlines and edges, where nothing is in front of them.
        closest = maximum_filter(depth, 3)
        farthest = -maximum_filter(-depth, 3)
        dark = gaussian_filter(np.where(seen & ~on_floor, 1 - tone, 0.0), resolution * 0.4)

        def visible(line3d: np.ndarray, slack: float) -> tuple[Stroke, np.ndarray]:
            lx, ly, ln = view.project(line3d)
            line = lx + 1j * ly
            inside = look(line, np.ones(shape), 0.0) > 0
            return line, inside & (ln * (1 + slack) >= look(line, farthest, 0.0))

        def dense(line3d: np.ndarray) -> np.ndarray:
            lx, ly, _ = view.project(line3d[:, :3])
            s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(lx), np.diff(ly)))])
            t = np.linspace(0, s[-1], max(2, int(s[-1] / 0.2)))
            return np.stack([np.interp(t, s, line3d[:, i]) for i in range(line3d.shape[1])], -1)

        outlines = [([line], p.slack) for p in model.patches for line in _silhouettes(p, view.eye)]
        for lines, slack in ((model.edges, 0.0008), *outlines):
            for line3d in lines:
                line, on = visible(dense(line3d), slack)
                on = _close_gaps(on, 3)
                for start, stop in np.flatnonzero(np.diff(np.concatenate([[0], on.astype(int), [0]]))).reshape(-1, 2):
                    run = line[start:stop]
                    length = np.abs(np.diff(run)).sum()
                    if length < 0.35:
                        continue
                    heavy = float(look(run, dark, 0.0).mean())
                    straight = abs(run[-1] - run[0]) > 0.98 * length
                    self.line(run, shake=0.10 * detail, twice=min(0.5, 0.15 + 0.9 * heavy), overshoot=0.5 * detail if straight and length > 6 else 0)
        for line3d in model.details:
            line, on = visible(dense(line3d), 0.0008)
            on &= look(line, tone, 1.0) < 0.55 + 0.35 * self.rng.random()
            self._runs(line, on, 1.0, 9, shake=0.08)

        # Shading that follows round forms.
        for i, p in enumerate(patches):
            if not p.contour:
                continue
            grid = p.points if p.contour == "rows" else p.points.swapaxes(0, 1)
            lx, ly, _ = view.project(grid)
            flat = lx + 1j * ly
            across, tangent = np.diff(flat, axis=0), np.gradient(flat, axis=1)[:-1]
            steps = np.abs(across).max(1)
            apart = np.abs((across * np.conj(tangent)).imag) / np.maximum(np.abs(tangent), 1e-9)  # square to the lines
            along = np.concatenate([[0], np.cumsum(steps)])
            for number, s in enumerate(np.arange(0.3, along[-1], p.contour_gap * detail), start=1):
                s += self.rng.uniform(-0.15, 0.15)
                k = int(np.clip(np.searchsorted(along, s) - 1, 0, len(along) - 2))
                f = np.clip((s - along[k]) / max(along[k + 1] - along[k], 1e-9), 0, 1)
                path = dense(np.column_stack([grid[k] * (1 - f) + grid[k + 1] * f, apart[k] / max(steps[k], 1e-9)]))
                line, on = visible(path[:, :3], 0.0008)
                # Where the lines run together, only every second, fourth or eighth one goes on.
                on &= path[:, 3] * (number & -number) > 0.6
                on &= (look(line, owner, -1) == i) & (look(line, tone, 1.0) < 0.66 + self.rng.uniform(-0.08, 0.08))
                self._runs(line, on, 0.7, None, shake=0.05)

        # Leonardo was left-handed, so his hatching runs down to the right. Darker places get lines
        # between the first ones, and only the darkest a crossing layer, so that a pen can't fill them in.
        curved = np.isin(owner, [i for i, p in enumerate(patches) if p.contour])
        self._shade(np.where(curved | on_floor, 1.0, tone), owner, box, look, detail,
                    ((0.66, 1.1, 50, 0.46), *([(0.24, 1.3, 100, None)] if detail >= 1 else [])))
        self._shade(np.where(curved, tone, 1.0), owner, box, look, detail, ((0.36, 1.1, 50, None),))
        self._shade(np.where(on_floor, tone, 1.0), owner, box, look, detail, ((0.80, 1.1, 8, 0.55),))

    def _shade(self, tone: np.ndarray, owner: np.ndarray, box, look, detail: float, layers) -> None:
        """Hatch where the tone is under `threshold`, with more lines halfway where it is under `between`."""
        x0, y0, x1, y1 = box
        middle, reach = complex(x0 + x1, y0 + y1) / 2, abs(complex(x1 - x0, y1 - y0)) / 2
        for threshold, gap, angle, between in layers:
            gap *= 0.4 + 0.6 * detail  # a small drawing needs finer hatching, but the pen stays as wide
            first = len(self.strokes)
            d = np.exp(1j * math.radians(angle))
            for n, k in enumerate(np.arange(-reach, reach, gap / 2)):
                limit = between if n % 2 else threshold
                if limit is None:
                    continue
                turn = np.exp(1j * self.rng.uniform(-0.002, 0.002))
                line = middle + 1j * d * (k + self.rng.uniform(-0.07, 0.07) * gap) + d * turn * np.arange(-reach, reach, 0.14)
                on = look(line, tone, 1.0) < limit + self.rng.uniform(-0.04, 0.04)
                same = np.concatenate([[True], np.diff(look(line, owner, -1)) == 0])  # lift the pen between parts
                self._runs(line, _close_gaps(on, 3) & same, 2.2 if angle == 100 else 1.1, None, shake=0.05)

            def clear(way: Stroke) -> bool:
                return len(set(look(way, owner, -1))) == 1 and bool((look(way, tone, 1.0) < threshold + 0.12).all())

            self._zigzag(first, gap, clear)

    @staticmethod
    def _lit(points: np.ndarray, triangles: np.ndarray, world: np.ndarray, toward: np.ndarray) -> np.ndarray:
        """1 where the light reaches, 0 in shadow, with a slightly soft edge."""
        u, v, w = frame(toward)
        size = 900
        a, b, height = points @ u, points @ v, points @ w
        used = np.unique(triangles)
        low = np.array([a[used].min(), b[used].min()])
        scale = (size - 5) / max(np.ptp(a[used]), np.ptp(b[used]))
        bottom = height[used].min() - 1
        blocker, _, _ = _raster((size, size), (a - low[0]) * scale + 2, (b - low[1]) * scale + 2, height - bottom, None,
                                triangles, np.zeros(len(triangles), dtype=int))
        ix, iy = ((world @ u) - low[0]) * scale + 2, ((world @ v) - low[1]) * scale + 2
        mine = world @ w - bottom
        total = np.zeros(mine.shape)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                jx, jy = np.rint(ix + dx).astype(int), np.rint(iy + dy).astype(int)
                good = (jx >= 0) & (jy >= 0) & (jx < size) & (jy < size)
                near = np.where(good, blocker[np.clip(jy, 0, size - 1), np.clip(jx, 0, size - 1)], 0)
                total += (near == 0) | (near <= mine + 0.02)
        return total / 9

    @staticmethod
    def _corners(distance: np.ndarray, seen: np.ndarray, resolution: float) -> np.ndarray:
        """Where something close by stands in front: the dark in corners and under parts."""
        filled = np.where(seen, distance, np.nanmax(distance) if seen.any() else 1.0)
        total = np.zeros(distance.shape)
        for mm, depth in ((1.2, 0.25), (3.0, 0.7)):
            behind = filled - gaussian_filter(filled, mm * resolution / 2)
            total += np.clip(behind / depth, 0, 1) * 0.5
        return total


def _as_line(s: Stroke) -> shapely.LineString:
    return shapely.linestrings(np.column_stack([s.real, s.imag]))


def _close_gaps(on: np.ndarray, size: int) -> np.ndarray:
    """Ignore breaks of up to `size` samples."""
    on = on.copy()
    changes = np.flatnonzero(np.diff(np.concatenate([[1], on.astype(int), [1]])))
    for start, stop in changes.reshape(-1, 2):
        if 0 < start and stop < len(on) and stop - start <= size:
            on[start:stop] = True
    return on


def _silhouettes(patch: Patch, eye: np.ndarray) -> list[np.ndarray]:
    """Lines where a curved surface turns away from the eye."""
    p, n = patch.points, np.asarray(patch.normals)
    g = ((eye - p) * n).sum(-1)
    if (g > 0).all() or (g < 0).all():
        return []
    rows, cols = g.shape
    links: dict[tuple, list] = defaultdict(list)
    places: dict[tuple, np.ndarray] = {}

    def crossing(a, b):
        if (g[a] > 0) == (g[b] > 0):
            return None
        key = (min(a, b), max(a, b))
        if key not in places:
            f = g[a] / (g[a] - g[b])
            places[key] = p[a] * (1 - f) + p[b] * f
        return key

    change = np.abs(np.diff(np.stack([g[:-1, :-1], g[1:, :-1], g[1:, 1:], g[:-1, 1:]]) > 0, axis=0)).any(0)
    for i, j in zip(*np.nonzero(change)):
        a, b, c, d = (i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)
        for tri in ((a, b, c), (a, c, d)):
            ends = [k for k in (crossing(tri[0], tri[1]), crossing(tri[1], tri[2]), crossing(tri[2], tri[0])) if k]
            if len(ends) == 2:
                links[ends[0]].append(ends[1])
                links[ends[1]].append(ends[0])
    lines, left = [], set(links)
    while left:
        start = next((k for k in left if len(links[k]) == 1), None) or next(iter(left))
        chain, at = [start], start
        left.discard(start)
        while (step := next((k for k in links[at] if k in left), None)) is not None:
            chain.append(step)
            left.discard(step)
            at = step
        if len(chain) > 2:
            lines.append(np.array([places[k] for k in chain]))
    return lines
