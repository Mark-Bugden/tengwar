"""Tracing a font glyph into pen strokes: its centre lines, as a pen of even width would draw it.

The glyph is thinned to a one-pixel skeleton, which is split into paths between its ends and junctions.
Paths that run straight on through a junction join into one stroke, as a stem crossed by a branch is
drawn as one stroke and a branch. Then the skeleton's usual faults are mended: the short spurs it grows
into corners and square ends are cut off, the paths bent near a junction are trimmed and run straight
to the stroke they meet, free ends are run out to the end of the ink, and sharp corners, which the
skeleton rounds off, are put back. A dot becomes a single point.

All lengths are in units of the glyph's stroke width, so the same settings suit any size.
"""

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from skimage.morphology import skeletonize

NEIGHBOURS = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]

SPUR = 1.2  # a branch from a junction to a free end shorter than this is a spur, and is cut off
TRIM = 1.0  # how much of each path is trimmed where it meets a junction
MERGE = 2.0  # junctions closer than this are one junction, as where two strokes cross at a slant
CARRY_ON = 15  # a short branch that turns from another edge by less than this, in degrees, is kept
STRAIGHT = 35  # two paths through a junction join into one stroke if they turn by less than this, in degrees
CORNER = 50  # a turn sharper than this, in degrees, between two straight runs is a corner
DOT = 2.2  # a separate, roundish blob of ink no longer than this is a dot
STRAIGHTEN = 0.6  # how far a straightened stroke may stray from the skeleton


def stroke_width(mask):
    """The typical stroke width in pixels: twice the median distance from the skeleton to the edge."""
    skeleton = skeletonize(mask)
    distance = ndimage.distance_transform_edt(mask)
    return 2 * float(np.median(distance[skeleton]))


def trace(mask, width=None, tolerance=1.0, straight=False):
    """The glyph's strokes, each a list of (x, y) points in pixels, with y down as in the image.

    `width` is the font's stroke width in pixels; by default it is measured from this glyph, which is
    wrong for a glyph that is only dots. Each stroke is simplified to the fewest points that stay within
    `tolerance` pixels of the skeleton. `straight` says the glyph is made of straight strokes only, as
    runes are: each stroke is then straightened, and a stroke that stops where it meets another is run
    on to where their lines cross.
    """
    if width is None:
        width = stroke_width(mask)
    labels, count = ndimage.label(mask, structure=np.ones((3, 3)))
    strokes = []
    for index in range(1, count + 1):
        component = labels == index
        rows, cols = np.nonzero(component)
        extent = sorted((np.ptp(rows) + 1, np.ptp(cols) + 1))
        if extent[1] <= DOT * width and extent[1] < 1.6 * extent[0]:
            strokes.append([(float(cols.mean()), float(rows.mean()))])
            continue
        strokes += trace_component(component, width, tolerance, straight)
    return strokes


def trace_component(mask, width, tolerance, straight):
    graph = Graph(skeletonize(mask))
    graph.prune(SPUR * width, None if straight else width)
    graph.merge_junctions(MERGE * width)
    paths = graph.strokes(width)
    strokes, ends = [], []
    for path, free in paths:
        points = np.array([(c, r) for r, c in path], dtype=float)
        for end, is_free in zip((0, 1), free, strict=True):
            if is_free and len(points) > 1:
                points = extend_to_ink(points, end, mask, width)
        points = sharpen_corners(points, width, mask)
        strokes.append(simplify(points, max(tolerance, STRAIGHTEN * width) if straight else tolerance))
        ends.append(free)
    if straight:
        tolerance = max(tolerance, STRAIGHTEN * width)
        strokes = [start_at_corner(stroke, tolerance) for stroke in strokes]
        strokes = [close_corners(stroke, width, mask) for stroke in strokes]
        strokes = meet_lines(strokes, ends, width)
        strokes = join_close_ends(strokes, ends, width)
        strokes = run_stems_to_ink(strokes, mask, width)
    return [[tuple(p) for p in stroke] for stroke in strokes]


def is_closed(stroke):
    return len(stroke) > 2 and np.allclose(stroke[0], stroke[-1])


def start_at_corner(stroke, tolerance):
    """Start a closed stroke at its sharpest corner, rather than wherever the skeleton's ring began."""
    if not is_closed(stroke):
        return stroke
    ring = stroke[:-1]
    turns = []
    for k in range(len(ring)):
        u, v = ring[k] - ring[k - 1], ring[(k + 1) % len(ring)] - ring[k]
        norm = np.hypot(*u) * np.hypot(*v)
        turns.append(np.arccos(np.clip(np.dot(u, v) / norm, -1, 1)) if norm else 0)
    k = int(np.argmax(turns))
    rotated = np.concatenate([ring[k:], ring[:k], ring[k : k + 1]])
    return simplify(rotated, tolerance)


def close_corners(stroke, width, mask):
    """Make a short piece between two straight runs into one corner, where the runs' lines cross.

    The corner repair on the skeleton can't see a corner where a ring of skeleton begins and ends, so a
    closed stroke can keep a corner cut off by a short piece, as at the left of certh 44's diamond.
    """
    closed = is_closed(stroke)
    points = list(stroke[:-1] if closed else stroke)
    changed = True
    while changed and len(points) > 3:
        changed = False
        count = len(points)
        last = count if closed else count - 2
        for k in range(0 if closed else 1, last):
            a, b = points[k], points[(k + 1) % count]
            before, after = points[k - 1], points[(k + 2) % count]
            if not closed and k + 2 >= count:
                continue
            if np.hypot(*(b - a)) >= 1.5 * width:
                continue
            if np.hypot(*(a - before)) < 2 * width or np.hypot(*(after - b)) < 2 * width:
                continue
            meet = line_crossing(before, a, b, after)
            if meet is None or np.hypot(*(meet - (a + b) / 2)) > 2 * width or not on_ink(meet, mask):
                continue
            points[k] = meet
            del points[(k + 1) % count]
            changed = True
            break
    points = np.array(points)
    return np.concatenate([points, points[:1]]) if closed else points


def join_close_ends(strokes, ends, width):
    """Join stroke ends that stop at a junction within a stroke width of each other at one point, their
    middle, as a writer draws two strokes meeting a third at the same place."""
    strokes = [stroke.copy() for stroke in strokes]
    tips = [
        (i, 0 if side == 0 else len(stroke) - 1)
        for i, stroke in enumerate(strokes)
        for side, free in enumerate(ends[i])
        if not free and not is_closed(stroke) and len(stroke) > 1
    ]
    for a in range(len(tips)):
        for b in range(a + 1, len(tips)):
            (i, k), (j, m) = tips[a], tips[b]
            if (i, k) != (j, m) and 0 < np.hypot(*(strokes[i][k] - strokes[j][m])) < width:
                middle = (strokes[i][k] + strokes[j][m]) / 2
                strokes[i][k] = strokes[j][m] = middle
    return strokes


def run_stems_to_ink(strokes, mask, width):
    """Run an upright stroke on to the end of its ink where a corner or end stops short of it.

    Where a font joins a diagonal to the end of a stem, the two centre lines cross inside the ink, short
    of the stem's end, as at the corners of certh 38. A writer runs the stem to its end, so the corner
    moves there, as long as no other stroke covers that ink.
    """
    strokes = [stroke.copy() for stroke in strokes]
    for i, stroke in enumerate(strokes):
        closed = is_closed(stroke)
        for k in range(len(stroke)):
            neighbours = [k - 1, k + 1] if 0 < k < len(stroke) - 1 else [1] if k == 0 else [k - 1]
            if closed and k in (0, len(stroke) - 1):
                neighbours = [1, len(stroke) - 2]
            for n in neighbours:
                direction = stroke[k] - stroke[n]
                length = np.hypot(*direction)
                # Only a stem: an upright run, within 15 degrees, at least two stroke widths long.
                if length < 2 * width or abs(direction[0]) > 0.27 * length:
                    continue
                direction = direction / length
                reach = ink_run(stroke[k], direction, mask, 4 * width)
                if reach < 0.3 * width:
                    continue
                middle = stroke[k] + direction * reach / 2
                others = [
                    (strokes[j][m], strokes[j][m + 1])
                    for j in range(len(strokes))
                    for m in range(len(strokes[j]) - 1)
                    if not (j == i and (m == k or m == k - 1 or (closed and k == 0 and m == len(stroke) - 2)))
                ]
                if all(point_segment_distance(middle, p, q) > 0.5 * width for p, q in others):
                    stroke[k] = stroke[k] + direction * reach
                    if closed and k == 0:
                        stroke[-1] = stroke[0]
                    break
    return strokes


def ink_run(start, direction, mask, limit):
    """How far the ink runs on from `start` in `direction`, up to `limit` pixels. Points are (x, y)."""
    step = 0.0
    while step < limit:
        x, y = start + (step + 0.5) * direction
        if not on_ink((x, y), mask):
            break
        step += 0.5
    return step


def meet_lines(strokes, ends, width):
    """Run each stroke end that stops at a junction on, or back, to where its line crosses the line of
    the nearest straight run of another stroke, as where a branch meets a stem at a narrow angle."""
    segments = [(i, k) for i, stroke in enumerate(strokes) for k in range(len(stroke) - 1)]
    strokes = [stroke.copy() for stroke in strokes]
    for i, stroke in enumerate(strokes):
        closed = is_closed(stroke)
        for side, free in enumerate(ends[i]):
            if free or closed or len(stroke) < 2:
                continue
            # A short last bend is the skeleton turning into the junction: drop it.
            while (
                len(stroke) > 2
                and np.hypot(*(stroke[0 if side == 0 else -1] - stroke[1 if side == 0 else -2])) < 1.5 * width
            ):
                stroke = stroke[1:] if side == 0 else stroke[:-1]
            strokes[i] = stroke
            tip, inner = (stroke[0], stroke[1]) if side == 0 else (stroke[-1], stroke[-2])
            own = 0 if side == 0 else len(stroke) - 2
            best = None
            for j, k in segments:
                if j == i and abs(k - own) < 2:
                    continue
                p, q = strokes[j][k], strokes[j][k + 1]
                distance = point_segment_distance(tip, p, q)
                if distance < 1.5 * width and (best is None or distance < best[0]):
                    best = (distance, p, q, j)
            if best is None:
                continue
            meet = line_crossing(inner, tip, best[1], best[2])
            if meet is not None and np.hypot(*(meet - tip)) < 4 * width:
                # Meeting another stroke just short of its end, it meets it at the end, as the arms of
                # certh 51a meet the tops of its stems.
                other = strokes[best[3]]
                for end in (other[0], other[-1]):
                    if np.hypot(*(meet - end)) < 2 * width:
                        meet = end.copy()
                stroke[0 if side == 0 else -1] = meet
    return strokes


def point_segment_distance(point, p, q):
    edge = q - p
    length = float(np.dot(edge, edge))
    t = 0.0 if length == 0 else float(np.clip(np.dot(point - p, edge) / length, 0, 1))
    return float(np.hypot(*(point - (p + t * edge))))


def line_crossing(a, b, p, q):
    """Where the line through a and b crosses the line through p and q, or None if they are near parallel."""
    d, e = b - a, q - p
    denominator = d[0] * e[1] - d[1] * e[0]
    if abs(denominator) < 0.05 * np.hypot(*d) * np.hypot(*e):  # within about 3 degrees
        return None
    t = ((p - a)[0] * e[1] - (p - a)[1] * e[0]) / denominator
    return a + t * d


class Graph:
    """A skeleton as nodes (free ends and junctions) joined by edges (paths of pixels)."""

    def __init__(self, skeleton):
        pixels = set(zip(*(a.tolist() for a in np.nonzero(skeleton)), strict=True))
        # Link each pixel to its neighbours, leaving out a diagonal link wherever an orthogonal pair of
        # links also joins the two pixels, so that a pixel in the middle of a line has exactly two links.
        links = {p: [] for p in pixels}
        for r, c in pixels:
            for dr, dc in NEIGHBOURS:
                q = (r + dr, c + dc)
                if q not in pixels:
                    continue
                if dr and dc and ((r + dr, c) in pixels or (r, c + dc) in pixels):
                    continue
                links[(r, c)].append(q)
        special = {p for p in pixels if len(links[p]) != 2}
        # Neighbouring junction pixels form one node.
        self.node_of = {}
        self.nodes = {}  # node id -> its pixels
        for p in special:
            if p in self.node_of:
                continue
            group, todo = [], [p]
            self.node_of[p] = len(self.nodes)
            while todo:
                q = todo.pop()
                group.append(q)
                for n in links[q]:
                    if n in special and n not in self.node_of:
                        self.node_of[n] = len(self.nodes)
                        todo.append(n)
            self.nodes[len(self.nodes)] = group
        # Walk from each node along the line pixels to the next node.
        self.edges = []  # [start node, end node, pixels]
        seen = set()
        for node, group in self.nodes.items():
            for start in group:
                for step in links[start]:
                    if step in self.node_of:
                        if self.node_of[step] != node and (step, start) not in seen:
                            seen.add((start, step))
                            self.edges.append([node, self.node_of[step], [start, step]])
                        continue
                    if step in seen:
                        continue
                    path, previous, current = [start], start, step
                    while current not in self.node_of:
                        seen.add(current)
                        path.append(current)
                        following = [n for n in links[current] if n != previous]
                        if not following:
                            break
                        previous, current = current, following[0]
                        if current in seen:
                            break
                    path.append(current)
                    end = self.node_of.get(current)
                    if end is not None:
                        self.edges.append([node, end, path])
        # A ring with no ends or junctions, like a letter o.
        for p in pixels:
            if p in seen or p in self.node_of:
                continue
            path, previous, current = [p], None, p
            seen.add(p)
            while True:
                following = [n for n in links[current] if n != previous and (n not in seen or n == p)]
                if not following:
                    break
                previous, current = current, following[0]
                path.append(current)
                if current == p:
                    break
                seen.add(current)
            node = len(self.nodes)
            self.nodes[node] = [p]
            self.edges.append([node, node, path])

    def degree(self, node):
        return sum((a == node) + (b == node) for a, b, _ in self.edges)

    def centre(self, node):
        return np.mean(self.nodes[node], axis=0)

    def prune(self, length, width=None):
        """Cut off short branches that run from a junction to a free end, until none are left.

        All the spurs at a junction go at once: a square stroke end grows two, one to each corner, and
        cutting one alone would leave the stroke bending into the other. Given `width`, a short branch
        that carries straight on from another edge is kept, as where the top bar of alda runs on past
        the curve that leaves it.
        """
        while True:
            spurs = {}
            for edge in self.edges:
                a, b, path = edge
                if a == b or path_length(path) >= length:
                    continue
                degrees = self.degree(a), self.degree(b)
                if min(degrees) == 1 and max(degrees) >= 3:
                    junction = a if degrees[0] >= 3 else b
                    if width is not None and self.carries_on(edge, junction, width):
                        continue
                    spurs.setdefault(junction, []).append(edge)
            if not spurs:
                break
            for junction, edges in spurs.items():
                if len(edges) == self.degree(junction):
                    edges = sorted(edges, key=lambda edge: path_length(edge[2]))[:-2]
                for edge in edges:
                    self.edges.remove(edge)
            self.join_through_bends()
        self.join_through_bends()

    def carries_on(self, spur, junction, width):
        """Whether a short branch continues another edge at the junction in a straight line."""
        if path_length(spur[2]) < 0.6 * width:
            return False
        own = leaving(spur[2], 0 if spur[0] == junction else 1, width)
        for edge in self.edges:
            if edge is spur:
                continue
            for side in (0, 1):
                if edge[side] == junction and turn(own, leaving(edge[2], side, width)) < CARRY_ON:
                    return True
        return False

    def join_through_bends(self):
        """Join the two edges at each node they alone meet, so that the node disappears."""
        changed = True
        while changed:
            changed = False
            for node in list(self.nodes):
                ends = [
                    (i, side) for i, edge in enumerate(self.edges) for side in (0, 1) if edge[side] == node
                ]
                if len(ends) != 2 or ends[0][0] == ends[1][0]:
                    continue
                (i, side_i), (j, side_j) = ends
                first = self.edges[i] if side_i == 1 else reverse(self.edges[i])
                second = self.edges[j] if side_j == 0 else reverse(self.edges[j])
                joined = [first[0], second[1], first[2] + second[2][1:]]
                self.edges = [edge for k, edge in enumerate(self.edges) if k not in (i, j)] + [joined]
                del self.nodes[node]
                changed = True
                break

    def merge_junctions(self, length):
        """Make junctions joined by a very short edge into one, as where two strokes cross at a slant."""
        while True:
            short = [
                edge
                for edge in self.edges
                if edge[0] != edge[1]
                and path_length(edge[2]) < length
                and self.degree(edge[0]) >= 3
                and self.degree(edge[1]) >= 3
            ]
            if not short:
                return
            a, b, _ = short[0]
            self.edges.remove(short[0])
            self.nodes[a] = self.nodes[a] + self.nodes.pop(b)
            for edge in self.edges:
                for side in (0, 1):
                    if edge[side] == b:
                        edge[side] = a
            # Other short edges between the two are now tiny loops, which are not strokes.
            self.edges = [e for e in self.edges if not (e[0] == e[1] == a and path_length(e[2]) < 2 * length)]

    def strokes(self, width):
        """Join the edges into strokes, and say which of each stroke's two ends is free.

        At each junction, the two edges that run straightest through it join into one stroke, and so on
        while a pair turns by less than STRAIGHT. The other edges end at the stroke they run into.
        """
        trim = TRIM * width
        ends = {}  # node -> [(edge index, side)]
        for i, (a, b, _) in enumerate(self.edges):
            ends.setdefault(a, []).append((i, 0))
            ends.setdefault(b, []).append((i, 1))
        paths = [list(edge[2]) for edge in self.edges]
        partner, meet = {}, {}
        junctions = {node: ends_here for node, ends_here in ends.items() if len(ends_here) >= 3}
        directions = {}
        for _node, ends_here in junctions.items():
            for end in ends_here:
                directions[end] = leaving(paths[end[0]], end[1], width)
            free = list(ends_here)
            while len(free) >= 2:
                best = min(
                    ((e, f) for k, e in enumerate(free) for f in free[k + 1 :]),
                    key=lambda pair: turn(directions[pair[0]], directions[pair[1]]),
                )
                if turn(directions[best[0]], directions[best[1]]) > STRAIGHT:
                    break
                partner[best[0]], partner[best[1]] = best[1], best[0]
                free.remove(best[0])
                free.remove(best[1])
            if len(free) == len(ends_here):
                # Nothing runs straight through, as at the tip of an arrow: the strokes meet at one point,
                # where their lines come closest together.
                meet[_node] = closest_point(
                    [
                        (np.array(paths[i][0 if side == 0 else -1], dtype=float), directions[(i, side)])
                        for i, side in free
                    ]
                )
        # Trim each path where it meets a junction, where the skeleton bends towards the other strokes.
        trimmed = {}
        for i, path in enumerate(paths):
            points = np.array(path, dtype=float)
            lo, hi = 0, len(points)
            for side in (0, 1):
                if (i, side) not in directions:
                    continue
                centre = self.centre(self.edges[i][side])
                distance = np.hypot(*(points - centre).T)
                if side == 0:
                    while lo < hi - 2 and distance[lo] < trim:
                        lo += 1
                else:
                    while hi > lo + 2 and distance[hi - 1] < trim:
                        hi -= 1
            trimmed[i] = points[lo:hi]
        # Walk the chains of partnered edges into strokes.
        used, chains = set(), []
        starts = [(i, side) for i in range(len(paths)) for side in (0, 1) if (i, side) not in partner]
        for start in starts + [(i, 0) for i in range(len(paths))]:
            if start[0] in used:
                continue
            chain, end = [], start
            while end[0] not in used:
                used.add(end[0])
                chain.append(end)
                far = (end[0], 1 - end[1])
                if far not in partner:
                    break
                end = partner[far]
            first, last = chain[0], (chain[-1][0], 1 - chain[-1][1])
            ring = len(chain) == 1 and self.edges[first[0]][0] == self.edges[first[0]][1]
            closed = (first in partner and partner[first] == last) or (
                ring and self.degree(self.edges[first[0]][0]) == 2
            )
            points = np.concatenate([trimmed[i] if side == 0 else trimmed[i][::-1] for i, side in chain])
            if closed and not (points[0] == points[-1]).all():
                points = np.concatenate([points, points[:1]])
            chains.append([points, closed, first, last])
        # An end that stops at a junction runs on to the stroke it meets there.
        result = []
        for k, (points, closed, first, last) in enumerate(chains):
            free = []
            for side, (i, edge_side) in enumerate((first, last)):
                node = self.edges[i][edge_side]
                if closed:
                    free.append(False)
                elif (
                    (i, edge_side) in directions
                    and node in meet
                    and np.hypot(*(meet[node] - self.centre(node))) < 3 * width
                ):
                    points = (
                        np.concatenate([points, [meet[node]]])
                        if side
                        else np.concatenate([[meet[node]], points])
                    )
                    free.append(False)
                elif (i, edge_side) in directions:
                    others = [other for j, (other, *_) in enumerate(chains) if j != k]
                    others.append(far_part(points, side, 3 * width))
                    points = run_on(points, 1 if side else 0, others, self.centre(node), width)
                    free.append(False)
                else:
                    free.append(self.degree(node) == 1)
            result.append(([tuple(p) for p in points], free))
        return result


def closest_point(lines):
    """The point nearest, in least squares, to all the lines, each given as a point and a unit direction."""
    matrix, vector = np.zeros((2, 2)), np.zeros(2)
    for point, direction in lines:
        projection = np.eye(2) - np.outer(direction, direction)
        matrix += projection
        vector += projection @ point
    return np.linalg.lstsq(matrix, vector, rcond=None)[0]


def far_part(points, side, length):
    """The stroke without its last `length` at the `side` end (0 for the start, 1 for the end)."""
    distance = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(points, axis=0).T))])
    if side:
        return points[distance <= distance[-1] - length]
    return points[distance >= length]


def reverse(edge):
    return [edge[1], edge[0], edge[2][::-1]]


def path_length(path):
    points = np.asarray(path, dtype=float)
    return float(np.hypot(*np.diff(points, axis=0).T).sum()) if len(points) > 1 else 0.0


def leaving(path, side, width):
    """The direction in which a path leaves its node at `side`, judged away from the node's distortion."""
    points = np.array(path if side == 0 else path[::-1], dtype=float)
    distance = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(points, axis=0).T))])
    total = distance[-1]
    near = points[np.searchsorted(distance, min(TRIM * width, total * 0.3))]
    far = points[min(np.searchsorted(distance, min(2.5 * width, total * 0.7)), len(points) - 1)]
    direction = far - near
    norm = np.hypot(*direction)
    return direction / norm if norm else np.array([0.0, 0.0])


def turn(a, b):
    """How far, in degrees, a path turns if it comes in along -a and leaves along b."""
    return float(np.degrees(np.arccos(np.clip(-np.dot(a, b), -1, 1))))


def run_on(points, end, others, centre, width):
    """Run the stroke on from one end (0 or 1) along its direction to the nearest other stroke it meets.

    Points here are (row, col) pixels. If it meets none nearby, it ends at the junction's centre.
    """
    points = points if end == 1 else points[::-1]
    tip = points[-1]
    direction = -leaving(points[::-1].tolist(), 0, width)
    norm = np.hypot(*direction)
    best = None
    if norm:
        direction = direction / norm
        reach = 3 * max(np.hypot(*(tip - centre)), 1.0)
        for other in others:
            for p, q in zip(other[:-1], other[1:], strict=True):
                hit = ray_hits_segment(tip, direction, p, q)
                if hit is not None and hit <= reach and (best is None or hit < best):
                    best = hit
    target = tip + best * direction if best is not None else centre
    points = np.concatenate([points, [target]])
    return points if end == 1 else points[::-1]


def ray_hits_segment(origin, direction, p, q):
    """How far along the ray the segment pq is crossed, or None."""
    edge = q - p
    denominator = direction[0] * edge[1] - direction[1] * edge[0]
    if abs(denominator) < 1e-9:
        return None
    offset = p - origin
    t = (offset[0] * edge[1] - offset[1] * edge[0]) / denominator
    u = (offset[0] * direction[1] - offset[1] * direction[0]) / denominator
    return t if t >= 0 and 0 <= u <= 1 else None


def extend_to_ink(points, end, mask, width):
    """Run a free end on in the stroke's own direction to where the ink ends. Points here are (x, y).

    The skeleton bends towards a corner of a square end, so the last stroke width of it is dropped, and
    the direction is taken from the stretch before that.
    """
    points = points if end == 1 else points[::-1]
    distance = arc_length(points)
    if distance[-1] < 3 * width:
        return points if end == 1 else points[::-1]
    kept = points[distance <= distance[-1] - width]
    tip = kept[-1]
    back = points[np.searchsorted(distance, distance[-1] - 3 * width)]
    direction = tip - back
    norm = np.hypot(*direction)
    if norm:
        direction = direction / norm
        step = 0.0
        while step < 4 * width:
            x, y = tip + (step + 0.5) * direction
            row, col = int(round(y)), int(round(x))
            if not (0 <= row < mask.shape[0] and 0 <= col < mask.shape[1]) or not mask[row, col]:
                break
            step += 0.5
        points = np.concatenate([kept, [tip + step * direction]])
    return points if end == 1 else points[::-1]


def arc_length(points):
    return np.concatenate([[0], np.cumsum(np.hypot(*np.diff(points, axis=0).T))])


def simplify(points, tolerance):
    """Ramer-Douglas-Peucker: the fewest points that stay within `tolerance` of the line."""
    points = np.asarray(points, dtype=float)
    if len(points) < 3:
        return points
    keep = np.zeros(len(points), dtype=bool)
    keep[0] = keep[-1] = True
    stack = [(0, len(points) - 1)]
    while stack:
        lo, hi = stack.pop()
        if hi - lo < 2:
            continue
        a, b = points[lo], points[hi]
        segment = b - a
        length = np.hypot(*segment)
        middle = points[lo + 1 : hi]
        if length == 0:
            distance = np.hypot(*(middle - a).T)
        else:
            distance = (
                np.abs(segment[0] * (middle[:, 1] - a[1]) - segment[1] * (middle[:, 0] - a[0])) / length
            )
        k = int(np.argmax(distance))
        if distance[k] > tolerance:
            keep[lo + 1 + k] = True
            stack += [(lo, lo + 1 + k), (lo + 1 + k, hi)]
    return points[keep]


def sharpen_corners(points, width, mask):
    """Put back the sharp corners that the skeleton rounds off, or grows a spur into.

    Where a stroke runs straight, turns sharply over a stretch no longer than a couple of stroke widths,
    then runs straight again, that stretch is replaced by the point where the two straight runs, extended,
    meet, as long as that point is on the ink.
    """
    if len(points) < 5:
        return points
    rough = simplify(points, 0.25 * width)
    index = [int(np.flatnonzero((points == p).all(axis=1))[0]) for p in rough]
    long = [np.hypot(*(b - a)) >= 2 * width for a, b in zip(rough[:-1], rough[1:], strict=True)]
    replaced = []  # (first index, last index, new point)
    k = 0
    while k < len(long):
        if not long[k]:
            k += 1
            continue
        # Segment k is a straight run; find the next straight run after a stretch of short ones.
        m = k + 1
        while m < len(long) and not long[m]:
            m += 1
        if m >= len(long):
            break
        a, b = rough[k + 1], rough[m]  # the corner stretch runs from vertex k + 1 to vertex m
        u, v = rough[k + 1] - rough[k], rough[m + 1] - rough[m]
        angle = np.degrees(np.arccos(np.clip(np.dot(u, v) / (np.hypot(*u) * np.hypot(*v)), -1, 1)))
        stretch = arc_length(points[index[k + 1] : index[m] + 1])[-1]
        if angle >= CORNER and stretch <= 3 * width:
            # Fit each run away from the corner, where the skeleton is true to the stroke.
            run_in = points[index[k] : max(index[k] + 2, index[k + 1] - int(1.5 * width))]
            run_out = points[min(index[m + 1] - 1, index[m] + int(1.5 * width)) : index[m + 1] + 1]
            meet = intersect(run_in, run_out, 0.3 * width)
            if meet is not None and np.hypot(*(meet - (a + b) / 2)) < 3 * width and on_ink(meet, mask):
                # Replace the bent ends of the two runs too, which the fits left out.
                first = max(index[k] + 1, index[k + 1] - int(1.5 * width))
                last = min(index[m + 1] - 1, index[m] + int(1.5 * width))
                replaced.append((first, last, meet))
        k = m
    for first, last, meet in reversed(replaced):
        points = np.concatenate([points[:first], [meet], points[last + 1 :]])
    return points


def on_ink(point, mask):
    x, y = point
    row, col = int(round(y)), int(round(x))
    return 0 <= row < mask.shape[0] and 0 <= col < mask.shape[1] and bool(mask[row, col])


def intersect(run_a, run_b, straightness):
    """Where the straight lines fitted to two runs of points cross.

    None if they are parallel, or if either run strays more than `straightness` from its line, so is
    a curve rather than a straight run.
    """
    lines = []
    for run in (run_a, run_b):
        if len(run) < 2:
            return None
        centre = run.mean(axis=0)
        _, _, vt = np.linalg.svd(run - centre)
        if np.abs((run - centre) @ vt[1]).max() > straightness:
            return None
        lines.append((centre, vt[0]))
    (p, d), (q, e) = lines
    matrix = np.array([d, -e]).T
    if abs(np.linalg.det(matrix)) < 1e-6:
        return None
    t, _ = np.linalg.solve(matrix, q - p)
    return p + t * d


def fit(mask, strokes, width, slack=2):
    """How well traced strokes follow a glyph, as two fractions between 0 and 1.

    Coverage: how much of the glyph's own skeleton lies within a stroke width of the strokes, so a
    missing stroke, or a curve traced as a straight bar, scores low. On ink: how much of the strokes lies
    on the glyph's ink, or within `slack` pixels of it, so a line cut across a loop scores low. Points
    are (x, y) pixels, as trace() returns them.
    """
    drawn = Image.new("L", (mask.shape[1], mask.shape[0]), 0)
    canvas = ImageDraw.Draw(drawn)
    samples = []
    for stroke in strokes:
        points = np.asarray(stroke, dtype=float)
        if len(points) > 1:
            canvas.line([tuple(p) for p in points], fill=255, width=1)
            for a, b in zip(points[:-1], points[1:], strict=True):
                steps = max(1, int(np.hypot(*(b - a))))
                samples += [a + (b - a) * t for t in np.linspace(0, 1, steps, endpoint=False)]
        canvas.point(tuple(points[-1]), fill=255)
        samples.append(points[-1])
    distance = ndimage.distance_transform_edt(np.asarray(drawn) == 0)
    skeleton = skeletonize(mask)
    coverage = float((distance[skeleton] <= width).mean()) if skeleton.any() else 1.0
    ink = ndimage.binary_dilation(mask, iterations=slack)
    on = [on_ink(point, ink) for point in samples]
    return coverage, float(np.mean(on)) if on else 1.0
