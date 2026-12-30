"""Find a quick way to draw a set of lines, as lifting the pen takes longer than drawing.

The lines form a network that is joined where they cross or touch. Every pen-up move
connects two loose ends, so ends are paired, at the least total cost, by going back over
a short bit of a line that is already there. Closed loops are drawn on the way past.
"""

from __future__ import annotations

import numpy as np
import shapely
import vpype
from scipy.optimize import linear_sum_assignment
from scipy.sparse import coo_matrix, csr_matrix
from scipy.sparse.csgraph import connected_components, dijkstra

Stride = tuple[int, int]  # two places on one line, drawn from the first to the second
Link = tuple[int, float, list[Stride]]  # the end it leads to, how far that is, and the way there

TOUCH = 0.25  # mm; about a pen's width, so joining such a gap hardly shows
RETRACE = 2.0  # mm of line to go over twice at most, to save a lift
LIFT = 20.0  # mm of drawing that take about as long as a lift


class _Network:
    """Places on the lines: both ends of each, and wherever they cross or touch.

    A place is a number. `line` and `at` say which line it is on and how far along.
    """

    def __init__(self, lines: list[np.ndarray]):
        count = len(lines)
        self.lines = lines
        self.along = [np.concatenate([[0], np.cumsum(np.abs(np.diff(line)))]) for line in lines]
        length = np.array([along[-1] for along in self.along])

        a, b = np.concatenate([line[:-1] for line in lines]), np.concatenate([line[1:] for line in lines])
        owner = np.repeat(np.arange(count), [len(line) - 1 for line in lines])
        start = np.concatenate([along[:-1] for along in self.along])
        pieces = shapely.linestrings(np.stack([a.real, a.imag, b.real, b.imag], 1).reshape(-1, 2, 2))
        tree = shapely.STRtree(pieces)

        # Crossings of piece i with piece j.
        i, j = tree.query(pieces, predicate="intersects")
        i, j = i[i < j], j[i < j]
        way_i, way_j, between = b[i] - a[i], b[j] - a[j], a[j] - a[i]
        cross = (way_i.conj() * way_j).imag
        real = (np.abs(cross) > 1e-9) & ~((owner[i] == owner[j]) & (j == i + 1))
        i, j, way_i, way_j, between, cross = (v[real] for v in (i, j, way_i, way_j, between, cross))
        t = np.clip((between.conj() * way_j).imag / cross, 0, 1)
        u = np.clip((between.conj() * way_i).imag / cross, 0, 1)

        # Ends of lines that touch piece s.
        ends = np.concatenate([[line[0] for line in lines], [line[-1] for line in lines]])
        e, s = tree.query(shapely.points(ends.real, ends.imag), predicate="dwithin", distance=TOUCH)
        way = b[s] - a[s]
        f = np.clip(((ends[e] - a[s]) * way.conj()).real / np.maximum(np.abs(way) ** 2, 1e-12), 0, 1)
        gap, near = np.abs(ends[e] - a[s] - f * way), start[s] + f * np.abs(way)
        other = (owner[s] != e % count) | (np.abs(near - np.where(e < count, 0, length[e % count])) > 2 * TOUCH)
        e, s, gap, near = e[other], s[other], gap[other], near[other]

        self.line = np.concatenate([np.arange(count), np.arange(count), owner[i], owner[j], owner[s]])
        self.at = np.concatenate([np.zeros(count), length, start[i] + t * np.abs(way_i), start[j] + u * np.abs(way_j), near])
        first = 2 * count
        self.joins = (
            np.concatenate([first + np.arange(len(i)), e]),
            np.concatenate([first + len(i) + np.arange(len(i)), first + 2 * len(i) + np.arange(len(e))]),
            np.concatenate([np.zeros(len(i)), gap]),
        )
        order = np.lexsort((self.at, self.line))
        same = self.line[order[1:]] == self.line[order[:-1]]
        p, q = order[:-1][same], order[1:][same]
        self.graph = csr_matrix(
            (np.concatenate([self.at[q] - self.at[p], self.joins[2]]) + 1e-6,
             (np.concatenate([p, self.joins[0]]), np.concatenate([q, self.joins[1]]))),
            shape=(len(self.at),) * 2,
        )

    def points(self, strides: list[Stride]) -> np.ndarray:
        """What the pen draws in these strides, going straight from each to the next."""
        out = []
        for p, q in strides:
            line, along = self.lines[self.line[p]], self.along[self.line[p]]
            low, high = sorted((self.at[p], self.at[q]))
            inside = line[(along > low) & (along < high)]
            first, last = np.interp([self.at[p], self.at[q]], along, line)
            out += [[first], inside if self.at[p] <= self.at[q] else inside[::-1], [last]]
        points = np.concatenate(out)
        return points[np.concatenate([[True], np.abs(np.diff(points)) > 1e-4])]


def _simplify(line: np.ndarray) -> np.ndarray:
    """Leave out points that make no visible difference."""
    if np.ptp(line.real) + np.ptp(line.imag) < 0.1:  # a dot
        return line
    return shapely.get_coordinates(shapely.LineString(np.stack([line.real, line.imag], 1)).simplify(0.03)) @ [1, 1j]


def _pair_ends(network: _Network, retrace: float) -> dict[int, Link]:
    """The links worth making, by the end they start from."""
    count = 2 * len(network.lines)
    came_from: dict[tuple[int, int], int] = {}
    cost: dict[tuple[int, int], float] = {}
    for first in range(0, count, 64):  # in parts, to save memory
        ends = np.arange(first, min(first + 64, count))
        away, before = dijkstra(network.graph, False, ends, return_predecessors=True, limit=retrace)
        k, place = np.nonzero(before >= 0)
        came_from.update(zip(zip(ends[k].tolist(), place.tolist()), before[k, place].tolist()))
        k, place = k[place < count], place[place < count]
        cost.update(zip(zip(ends[k].tolist(), place.tolist()), away[k, place].tolist()))

    # Give every end a partner, at the least total cost. An end that gets itself is left loose.
    pairs = np.array(list(cost), int).reshape(-1, 2)
    near = coo_matrix((np.ones(len(pairs)), pairs.T), shape=(count, count))
    group = connected_components(near, directed=False)[1]
    members = np.split(np.argsort(group, kind="stable"), np.cumsum(np.bincount(group))[:-1])
    seat = np.empty(count, int)
    for ends in members:
        seat[ends] = np.arange(len(ends))
    partner = np.arange(count)
    for number in np.flatnonzero(np.bincount(group) > 1):
        ends = members[number]
        table = np.full((len(ends), len(ends)), 1e6)
        np.fill_diagonal(table, LIFT)
        a, b = pairs[group[pairs[:, 0]] == number].T
        table[seat[a], seat[b]] = [cost[pair] for pair in zip(a.tolist(), b.tolist())]
        partner[ends] = ends[linear_sum_assignment(table)[1]]

    # This goes round in rings. Pair neighbours in each, leaving one out if it is odd.
    joins = set(zip(network.joins[0].tolist(), network.joins[1].tolist()))
    links: dict[int, Link] = {}
    todo = set(range(count))
    while todo:
        ring = [todo.pop()]
        while (after := int(partner[ring[-1]])) != ring[0]:
            ring.append(after)
            todo.remove(after)
        size = len(ring)
        ways = [[(ring[(k + m) % size], ring[(k + m + 1) % size]) for m in range(0, size - 1, 2)] for k in range(size)]
        for a, b in min(ways, key=lambda way: sum(cost[pair] for pair in way)):
            path = [b]
            while path[-1] != a:
                path.append(came_from[a, path[-1]])
            strides = [(p, q) for p, q in zip(path, path[1:]) if (p, q) not in joins and (q, p) not in joins]
            links[b] = a, cost[a, b], strides
            links[a] = b, cost[a, b], [(q, p) for p, q in reversed(strides)]
    return links


def _trails(network: _Network, links: dict[int, Link]) -> list[list[Stride]]:
    """Follow lines and links, then draw each closed trail on the way past, from one that touches it."""
    count = len(network.lines)
    line, at = network.line, network.at
    trail_of = np.full(count, -1)
    trails: list[list[Stride]] = []
    closing: list[int | None] = []  # how many strides the link that closes a trail has; None if it is open
    loose = [end for end in range(2 * count) if end not in links]
    for start in [*loose, *range(count)]:  # with no loose ends left, the rest are closed
        if trail_of[start % count] >= 0:
            continue
        parts, end = [], start
        while end is not None and trail_of[end % count] < 0:
            trail_of[end % count] = len(trails)
            far = (end + count) % (2 * count)
            after, length, strides = links.get(far, (None, 0.0, []))
            parts.append((length, [(end, far)], strides))
            end = after
        if end is not None:  # finish with the longest link, so that it can be left out
            worst = max(range(len(parts)), key=lambda k: parts[k][0])
            parts = parts[worst + 1 :] + parts[: worst + 1]
        closing.append(None if end is None else len(parts[-1][2]))
        trails.append([stride for _, drawn, link in parts for stride in drawn + link])

    def cut(trail: list[Stride], place: int) -> tuple[list[Stride], list[Stride]]:
        """Split a trail where the pen passes a place."""
        for k, (p, q) in enumerate(trail):
            if line[p] == line[place] and min(at[p], at[q]) <= at[place] <= max(at[p], at[q]):
                return [*trail[:k], (p, place)], [(place, q), *trail[k + 1 :]]
        raise AssertionError("every line is in a trail")

    a, b, gap = network.joins
    for k in np.argsort(gap, kind="stable"):
        p, q = int(a[k]), int(b[k])
        host, loop = trail_of[line[p]], trail_of[line[q]]
        if closing[loop] is None:
            p, q, host, loop = q, p, loop, host
        if host == loop or closing[loop] is None:
            continue
        before, after = cut(trails[host], p)
        end, start = cut(trails[loop], q)
        trails[host] = before + start + end + after
        trails[loop] = []
        trail_of[trail_of == loop] = host
    return [trail[: len(trail) - (extra or 0)] for trail, extra in zip(trails, closing) if trail]


def _order(ends: np.ndarray) -> list[tuple[int, bool]]:
    """Which line to draw next, and whether backwards, so that the pen travels little.

    Start with the nearest line each time, then keep turning round the parts of the tour
    that make it shorter (2-opt).
    """
    count = len(ends)
    left = np.ones(count, bool)
    here, tour = 0j, []
    for _ in range(count):
        away = np.where(left[:, None], np.abs(ends - here), np.inf)
        k, back = divmod(int(np.argmin(away)), 2)
        tour.append(2 * k + back)  # the end where the pen comes down; the other is tour ^ 1
        left[k] = False
        here = ends[k, 1 - back]
    tour, flat = np.array(tour), ends.ravel()
    shorter = True
    while shorter:
        shorter = False
        for i in range(count - 1):
            # Drawing lines i + 1 to j the other way round changes the moves before and after them.
            first, last = flat[tour], flat[tour ^ 1]
            before = np.abs(last[i] - first[i + 1]) - np.abs(last[i] - last[i + 1 :])
            after = np.abs(last[i + 1 : -1] - first[i + 2 :]) - np.abs(first[i + 1] - first[i + 2 :])
            gain = before + np.append(after, 0)
            j = int(np.argmax(gain))
            if gain[j] > 1e-6:
                tour[i + 1 : i + j + 2] = tour[i + 1 : i + j + 2][::-1] ^ 1
                shorter = True
    return [(int(t) // 2, bool(t % 2)) for t in tour]


def route(lines: list[np.ndarray], retrace: float = RETRACE) -> list[np.ndarray]:
    """The same ink in fewer strokes, in an order with little travel. Lengths are mm."""
    if not lines:
        return []
    joined = vpype.LineCollection([line if len(line) > 1 else np.repeat(line, 2) for line in lines])
    joined.merge(TOUCH)
    network = _Network([_simplify(line) for line in joined])
    strokes = [network.points(trail) for trail in _trails(network, _pair_ends(network, retrace))]
    ends = np.array([(stroke[0], stroke[-1]) for stroke in strokes])
    return [strokes[k][::-1] if back else strokes[k] for k, back in _order(ends)]
