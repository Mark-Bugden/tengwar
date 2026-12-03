"""Stroke variation: each picture's strokes are changed at random before they are drawn, as no two drawings
of a glyph by hand are the same (step 2, box 3).

- **Shape:** a smooth random displacement moves every part of the glyph a little, so lengths and angles
  change, curves bend, and lines that meet still meet.
- **Guide lines:** each drawing's size and height are fixed by the board's lines, so the displacement
  doesn't move points up or down near a line, and each line is missed only by a little: how near a stem
  comes to it. A letter with a stem up never drifts into the short letter with the same body.
- **Curves:** each curved piece bows out more or less. On the lines only its width changes, not its height.
- **Bends:** each straight line that no other line ends on may bend into a gentle curve, either way, as Mark
  draws rune branches (2026-12-03).
- **Joins:** wherever a line ends on another, or two lines meet at a corner, the line may stop short of the
  other (a gap) or run on past it (an overshoot). Strokes are split at their corners first, so this happens
  whether or not the traced strokes lift the pen there, and how a glyph is split into strokes doesn't matter
  (Mark, 2026-11-29).
- **Curls:** the right and left curls, single and doubled, turn anywhere from hardly at all to a tight
  spiral, and their stems lean from a little back to well forwards (Mark, 2026-11-29).

Nothing is mirrored: many cirth are mirror images of each other, and are different classes.

`amount` scales all of it: 1 is the medium amount, and AMOUNTS names the three on the amounts sheet. Above
the medium amount, the joins and the guide lines vary no more (STEADY). The random draws don't depend on it,
so one seed gives the same drawing at each amount, more or less changed.
"""

import numpy as np
from scipy import ndimage

from . import guides, render

AMOUNTS = {"low": 0.5, "medium": 1.0, "high": 1.5}

# Lengths in board units are fractions of the rune's height or the letter body's, so a glyph varies in
# proportion to its size. Lengths in pixels are of the 48×48 picture, as the pen's width is. All are for
# amount 1.
SHIFT = 0.05  # typical movement of a point by the smooth displacement, in board units
REACH = 0.35  # the distance over which the displacement changes, in board units
LINE = 0.03  # typical miss of a guide line, in board units; never more than twice this
FADE = 0.15  # within this distance of a guide line, up-and-down movement fades out, in board units
BULGE = 0.12  # typical change in how far a curve bows out, as a fraction
STRAIGHT = 0.08  # a piece that bows out less than this fraction of its length is a straight line
BEND = 0.05  # typical bow of a straight line bent into a curve, as a fraction of its length
BEND_POINTS = 9  # a straight line is bent through at least this many points
JOIN = 0.6  # the chance that a join gets a gap or an overshoot, half each
GAP = (1.0, 4.5)  # how far a line stops short of the line it meets, in pixels from its centre line
OVERSHOOT = (0.5, 3.0)  # how far a line runs on past the line it meets, in pixels
PAST_LINE = 0.06  # the furthest an overshoot takes a line past a guide line it crosses, in board units
# A sharper turn within a stroke than CORNER degrees is a corner, where two lines meet. A gentler one is a
# bend in one line, such as a curve the tracer has straightened, which a writer draws without a break.
CORNER = 55
LEG = 3.0  # pixels: both lines at a corner must be at least this long, so a tight curve isn't split
CURL_TURN = (40, 300)  # degrees the top of a curl turns through, from hardly curled to a tight spiral
CURL_LEAN = (-15, 50)  # degrees the stem of a curl leans from upright, forwards positive
# The gaps and overshoots at joins, and how far a glyph misses its guide lines, grow with `amount` only up to
# this, the medium amount. Above it, only the shapes vary more (step 4): a gap wider than the pen can open a
# closed shape, and the guide lines fix each drawing's size and height, so the height pairs stay apart.
STEADY = 1.0


def vary(strokes, script, rng, amount=1.0, on_lines=True, curl=0):
    """The strokes, each a list of (x, y) points in board units, varied at random.

    `on_lines` is false for a Tengwar mark, which code places beside its letter in box 5, so it keeps no
    guide lines. `curl` is -1 for a right curl, which turns clockwise as it rises, 1 for a left curl, and 0
    for anything else. Returns a list of strokes, each a list of (x, y) tuples.
    """
    px = render.scale(script)  # pixels per board unit
    steady = min(amount, STEADY)
    strokes = [np.asarray(s, dtype=float).reshape(-1, 2) for s in strokes]
    points = np.concatenate(strokes)
    bounds = points.min(axis=0), points.max(axis=0)
    if curl:
        pieces, joins = curled(strokes, curl, rng, amount), []
    else:
        pieces = [piece for s in strokes for piece in split_at_corners(s, LEG / px)]
        joins, touched = find_joins(pieces, guides.GUIDES["pen"] / 2 / px)
        pieces = bulged(pieces, touched, rng, amount, on_lines)
        pieces = bent(pieces, touched, rng, amount, script, on_lines, LEG / px)
    pieces, lines = displaced(pieces, bounds, script, rng, amount, on_lines, steady)
    pieces = with_joins(pieces, joins, rng, steady, px, lines if on_lines else [])
    return inside(pieces, script, px, bounds[1][0] - bounds[0][0])


def inside(pieces, script, px, width):
    """The pieces kept inside the picture: up and down within the frame, and squeezed across if they
    have grown wider than the picture, ink and all, or than the source, `width`, if it is wider still.
    Only the widest glyphs ever are."""
    bottom, top = guides.frame(script)
    points = np.concatenate(pieces)
    low, high = points[:, 0].min(), points[:, 0].max()
    room = max(top - bottom - guides.GUIDES["pen"] / px, width)
    squeeze = min(1.0, room / (high - low)) if high > low else 1.0
    middle = (low + high) / 2
    return [
        [(float(middle + (x - middle) * squeeze), float(np.clip(y, bottom, top))) for x, y in piece]
        for piece in pieces
    ]


def arc(points):
    """The distance along a polyline to each of its points."""
    return np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))])


def at(points, distance):
    """The point `distance` along a polyline."""
    s = arc(points)
    return np.array([np.interp(distance, s, points[:, 0]), np.interp(distance, s, points[:, 1])])


def split_at_corners(stroke, leg):
    """A stroke cut into pieces at each corner: a turn sharper than CORNER between two lines at least
    `leg` long. Each piece keeps the corner point, so the pieces still meet."""
    if len(stroke) < 3:
        return [stroke]
    cuts = []
    for i in range(1, len(stroke) - 1):
        a, b = stroke[i] - stroke[i - 1], stroke[i + 1] - stroke[i]
        la, lb = np.linalg.norm(a), np.linalg.norm(b)
        if min(la, lb) < leg:
            continue
        if np.degrees(np.arccos(np.clip(a @ b / (la * lb), -1, 1))) > CORNER:
            cuts.append(i)
    bounds = [0, *cuts, len(stroke) - 1]
    return [stroke[i : j + 1] for i, j in zip(bounds, bounds[1:], strict=False)]


def nearest(point, line):
    """The distance from a point to a polyline, and how far along the line the nearest point is (0 to 1)."""
    a, b = line[:-1], line[1:]
    ab = b - a
    lengths = np.einsum("ij,ij->i", ab, ab)
    t = np.clip(np.einsum("ij,ij->i", point - a, ab) / np.where(lengths > 0, lengths, 1), 0, 1)
    gaps = np.linalg.norm(a + t[:, None] * ab - point, axis=1)
    i = int(np.argmin(gaps))
    s = arc(line)
    return gaps[i], (s[i] + t[i] * np.sqrt(lengths[i])) / s[-1] if s[-1] > 0 else 0.0


def find_joins(pieces, tolerance):
    """Where lines meet: each end of a piece that lies on another piece, within `tolerance`, or on its own
    other end, as at the corner of a closed shape. Returns the joins as (piece, end) pairs, end 0 for the
    start and 1 for the end, and the set of pieces with another's end on their middle part."""
    joins, touched = [], set()
    for i, piece in enumerate(pieces):
        if len(piece) < 2:
            continue
        for end in (0, 1):
            point = piece[-end]
            if arc(piece)[-1] > 3 * tolerance and np.linalg.norm(piece[end - 1] - point) < tolerance:
                joins.append((i, end))  # closed on itself
                continue
            meets = False
            for j, other in enumerate(pieces):
                if j == i or len(other) < 2:
                    continue
                distance, where = nearest(point, other)
                if distance < tolerance:
                    meets = True
                    length = arc(other)[-1]
                    if tolerance < where * length < length - tolerance:
                        touched.add(j)
            if meets:
                joins.append((i, end))
    return joins, touched


def bulged(pieces, touched, rng, amount, on_lines):
    """Each curved piece bowed out more or less, keeping its ends. On the guide lines only the bow's
    width changes, so its height stays on the lines. A piece another line ends on is left alone, so the
    two still meet."""
    result = []
    for i, piece in enumerate(pieces):
        factor = np.clip(1 + rng.normal(0, BULGE * amount), 0.6, 1.5)
        if i in touched or len(piece) < 3:
            result.append(piece)
            continue
        bow, length = bow_of(piece)
        if length == 0 or is_straight(bow, length):
            result.append(piece)
            continue
        if on_lines:
            bow[:, 1] = 0
        result.append(piece + (factor - 1) * bow)
    return result


def bow_of(piece):
    """How far each point of a piece lies from the line between its ends, as vectors, and that line's
    length."""
    a, b = piece[0], piece[-1]
    chord = b - a
    length = np.linalg.norm(chord)
    if length == 0:
        return np.zeros_like(piece), 0.0
    t = (piece - a) @ chord / length**2
    return piece - (a + t[:, None] * chord), length


def is_straight(bow, length):
    return np.max(np.linalg.norm(bow, axis=1)) < STRAIGHT * length


def bent(pieces, touched, rng, amount, script, on_lines, shortest):
    """Each straight piece bent into a gentle curve, either way, keeping its ends, as a hand draws a line it
    means to be straight, such as a rune's branch (Mark, 2026-12-03): its middle moves sideways by about BEND
    of its length. A piece another line ends on is left alone, so the two still meet, and so is one shorter
    than `shortest`, and a Tengwar mark, whose bar would become a breve. Near a guide line, points aren't
    moved up or down, so a bar along a line stays on it."""
    lines = np.array(guides.board_lines(script), dtype=float)
    result = []
    for i, piece in enumerate(pieces):
        sag = np.clip(rng.normal(0, BEND * amount), -2.5 * BEND * amount, 2.5 * BEND * amount)
        bow, length = bow_of(piece)
        if not on_lines or sag == 0 or i in touched or length < shortest or not is_straight(bow, length):
            result.append(piece)
            continue
        if len(piece) < BEND_POINTS:
            piece = np.array([at(piece, s) for s in np.linspace(0, arc(piece)[-1], BEND_POINTS)])
        a, chord = piece[0], piece[-1] - piece[0]
        t = np.clip((piece - a) @ chord / length**2, 0, 1)
        offset = (sag * length * 4 * t * (1 - t))[:, None] * np.array([-chord[1], chord[0]]) / length
        nearness = np.min(np.abs(piece[:, 1:2] - lines[None, :]), axis=1)
        offset[:, 1] *= np.clip(nearness / FADE, 0, 1)
        result.append(piece + offset)
    return result


def field(points, bounds, rng, sigma, reach):
    """A smooth random displacement at each point: a grid of random pushes `reach` apart over `bounds`, the
    source's corners, each spread over about `reach`, scaled so that a point moves by about `sigma` in each
    direction. The grid is set by the source alone, so the draws don't depend on `amount`."""
    lo, hi = bounds[0] - reach, bounds[1] + reach
    gx = np.arange(lo[0], hi[0] + reach / 2, reach)
    gy = np.arange(lo[1], hi[1] + reach / 2, reach)
    centres = np.array([(x, y) for x in gx for y in gy])
    pushes = rng.normal(0, sigma, size=centres.shape)
    d2 = ((points[:, None, :] - centres[None, :, :]) ** 2).sum(axis=2)
    weights = np.exp(-d2 / (2 * reach**2))
    return weights @ pushes / np.sqrt((weights**2).sum(axis=1))[:, None]


def displaced(pieces, bounds, script, rng, amount, on_lines, steady):
    """Every point moved by one smooth random displacement, so lines that meet still meet. On the guide
    lines, points near a line aren't moved up or down, and each line is then moved a little as a whole, by
    the `steady` amount. Returns the pieces and the heights the glyph's lines have been moved to."""
    points = np.concatenate(pieces)
    shift = field(points, bounds, rng, SHIFT * amount, REACH)
    lines = np.array(guides.board_lines(script), dtype=float)
    misses = np.clip(rng.normal(0, LINE * steady, size=len(lines)), -2 * LINE * steady, 2 * LINE * steady)
    if on_lines:
        nearness = np.min(np.abs(points[:, 1:2] - lines[None, :]), axis=1)
        shift[:, 1] *= np.clip(nearness / FADE, 0, 1)
    moved = points + shift
    if on_lines:
        moved[:, 1] = guides.piecewise(moved[:, 1], lines, lines + misses)
    bounds = np.cumsum([0, *map(len, pieces)])
    return [moved[a:b] for a, b in zip(bounds, bounds[1:], strict=False)], lines + misses


def with_joins(pieces, joins, rng, amount, px, lines=()):
    """A gap or an overshoot at some of the joins. A gap never takes more than 40% of a line, and an
    overshoot never takes a line more than PAST_LINE beyond a guide line it crosses, as the glyph's
    `lines` have been moved, so a glyph stays on its lines."""
    pieces = list(pieces)
    for i, end in joins:
        chance, kind = rng.random(2)
        length = rng.uniform(*GAP) if kind < 0.5 else rng.uniform(*OVERSHOOT)
        if chance >= min(0.9, JOIN * amount):
            continue
        piece = pieces[i] if end == 0 else pieces[i][::-1]
        distance = length * amount / px
        if kind < 0.5:
            piece = trimmed(piece, min(distance, 0.4 * arc(piece)[-1]))
        else:
            piece = extended(piece, distance, 2.5 / px)
            piece[0] = short_of_lines(piece[1], piece[0], lines, PAST_LINE * amount)
        pieces[i] = piece if end == 0 else piece[::-1]
    return pieces


def short_of_lines(start, end, lines, past):
    """`end`, brought back towards `start` if need be, so it is no more than `past` beyond a line that the
    line from `start` crosses or leaves."""
    for line in lines:
        if (start[1] - line) * (end[1] - line) <= 0 and abs(end[1] - line) > past and end[1] != start[1]:
            end = start + (end - start) * (abs(line - start[1]) + past) / abs(end[1] - start[1])
    return end


def trimmed(piece, distance):
    """The piece with `distance` cut from its start."""
    s = arc(piece)
    return np.vstack([at(piece, distance), piece[s > distance]])


def extended(piece, distance, back):
    """The piece run on past its start by `distance`, in the direction it heads over its first `back`."""
    direction = piece[0] - at(piece, min(back, arc(piece)[-1]))
    norm = np.linalg.norm(direction)
    if norm == 0:
        return piece
    return np.vstack([piece[0] + direction / norm * distance, piece])


def curled(strokes, direction, rng, amount):
    """Each curl, one stroke, redrawn turning by a random amount, with its stem at a random lean. A doubled
    curl's two halves are drawn alike, as a writer would. Each keeps its size and centre."""
    turn, lean = rng.uniform(*CURL_TURN), rng.uniform(*CURL_LEAN)
    return [
        curl_one(s, direction, turn + rng.normal(0, 10), lean + rng.normal(0, 5), amount) for s in strokes
    ]


def curl_one(stroke, direction, turn, lean, amount, count=32):
    """One curl turning through `turn` degrees in `direction` as it rises, its stem leaning `lean` degrees.

    The curl is drawn from its foot, its lower end. A curl turns one way only, so any turn back the other
    way in the source, often a fault of the trace at a bold font's thick end, is straightened out first.
    Turning is then added or taken away towards the top, more and more as it goes, as a curl tightens, so
    the stem stays as the source draws it; then the whole curl is turned so the stem leans as asked. With
    `amount` below 1, the turn and lean stay nearer the source's.
    """
    if len(stroke) < 3:
        return stroke
    points = stroke if stroke[0, 1] <= stroke[-1, 1] else stroke[::-1]
    low, high = points.min(axis=0), points.max(axis=0)
    centre, size = (low + high) / 2, max(high - low)
    s = arc(points)
    t = np.linspace(0, s[-1], count)
    points = np.column_stack([np.interp(t, s, points[:, 0]), np.interp(t, s, points[:, 1])])
    steps = np.diff(points, axis=0)
    heading = ndimage.gaussian_filter1d(np.unwrap(np.arctan2(steps[:, 1], steps[:, 0])), 1.5, mode="nearest")
    heading = direction * np.maximum.accumulate(direction * heading)
    along = (np.arange(len(steps)) + 0.5) / len(steps)
    stem = along < 0.3
    own_turn = np.degrees(direction * (heading[-1] - heading[0]))
    own_lean = 90 - np.degrees(np.mean(heading[stem]))
    start = np.clip(own_turn, *CURL_TURN)
    turn = np.clip(start + amount * (turn - start), 25, 340)
    start = np.clip(own_lean, *CURL_LEAN)
    lean = np.clip(start + amount * (lean - start), -30, 65)
    ramp = np.clip((along - 0.25) / 0.75, 0, 1) ** 2
    heading = heading + direction * np.radians(turn - own_turn) * ramp
    heading += np.radians(90 - lean) - np.mean(heading[stem])
    step = np.linalg.norm(steps, axis=1).mean()
    curve = np.vstack([[0, 0], np.cumsum(step * np.column_stack([np.cos(heading), np.sin(heading)]), axis=0)])
    low, high = curve.min(axis=0), curve.max(axis=0)
    return (curve - (low + high) / 2) * size / max(high - low) + centre
