"""Warps: the whole drawing slanted, made wider or narrower, turned a little and wobbled, after its strokes
are varied (step 2, box 4).

The plan calls these warps of the image. They are made to the strokes before they are drawn instead, so
the pen keeps its width: the demo always redraws a drawing with the one even pen, so a training picture
whose lines were stretched wider than the pen would show something no visitor's drawing can.

- **Slant:** the drawing leans forwards or back, as handwriting does. Every point keeps its height, so the
  drawing stays on the guide lines.
- **Width:** the drawing is made a little wider or narrower. Its height is fixed by the lines.
- **Turn:** the drawing is turned by a degree or two, which moves its ends off the lines only a little.
- **Wobble:** each line wobbles like an unsteady hand: a fine random displacement of a fraction of a pixel,
  changing over a few pixels.

A Tengwar mark keeps no guide lines, since code places it beside its letter in box 5, so it is also made a
little taller or shorter, and may turn further. Nothing is mirrored.

`amount` scales all of it, as for stroke variation (vary.py), and the random draws don't depend on it.
"""

import numpy as np

from . import guides, render, vary

# All for amount 1. Angles are in degrees; lengths in pixels are of the 48×48 picture.
SLANT = (-10, 20)  # how far the drawing leans from upright, forwards positive
WIDTH = 0.15  # the drawing's width is scaled by up to this fraction either way
TURN = 2  # the drawing is turned by up to this either way
MARK_TURN = 8  # and a mark by up to this
MARK_HEIGHT = 0.15  # a mark's height is scaled by up to this fraction either way
WOBBLE = 0.4  # pixels: typical movement of a point by the wobble
WOBBLE_REACH = 3.0  # pixels: the distance over which the wobble changes
STEP = 0.5  # pixels: lines are cut into pieces this long, so they can wobble


def warp(strokes, script, rng, amount=1.0, on_lines=True):
    """The strokes, each a list of (x, y) points in board units, warped at random. `on_lines` is false for
    a Tengwar mark. Returns a list of strokes, each a list of (x, y) tuples."""
    px = render.scale(script)
    strokes = [np.asarray(s, dtype=float).reshape(-1, 2) for s in strokes]
    slant, width, turn, height = rng.uniform(-1, 1, size=4)
    slant = amount * (SLANT[0] + (SLANT[1] - SLANT[0]) * (slant + 1) / 2)
    width = 1 + amount * WIDTH * width
    turn = amount * (TURN if on_lines else MARK_TURN) * turn
    height = 1 if on_lines else 1 + amount * MARK_HEIGHT * height
    points = np.concatenate(strokes)
    low, high = points.min(axis=0), points.max(axis=0)
    centre = np.array([(low[0] + high[0]) / 2, 0.5 if on_lines else (low[1] + high[1]) / 2])
    matrix = linear(slant, width, turn, height)
    strokes = [(s - centre) @ matrix.T + centre for s in strokes]
    strokes = wobbled(strokes, script, rng, WOBBLE * amount / px, WOBBLE_REACH / px, STEP / px)
    return vary.inside(strokes, script, px, high[0] - low[0])


def linear(slant, width, turn, height=1.0):
    """The slant, width, height and turn as one 2×2 matrix acting on (x, y), in that order. Each has a
    positive determinant, so nothing is mirrored."""
    slanted = np.array([[1, np.tan(np.radians(slant))], [0, 1]])
    scaled = np.diag([width, height])
    a = np.radians(turn)
    turned = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
    return turned @ scaled @ slanted


def wobbled(strokes, script, rng, sigma, reach, step):
    """Each stroke cut into pieces `step` long, keeping its corners, then every point moved by one fine
    random displacement, about `sigma` in each direction and changing over about `reach`. The displacement
    is laid over the whole picture, so the random draws don't depend on the drawing's size."""
    dense = [densified(s, step) for s in strokes] if sigma > 0 else strokes
    points = np.concatenate(dense)
    bottom, top = guides.frame(script)
    middle = (points[:, 0].min() + points[:, 0].max()) / 2
    side = (top - bottom) / 2
    bounds = np.array([middle - side, bottom]), np.array([middle + side, top])
    moved = points + vary.field(points, bounds, rng, sigma, reach)
    ends = np.cumsum([0, *map(len, dense)])
    return [moved[a:b] for a, b in zip(ends, ends[1:], strict=False)]


def densified(stroke, step):
    """A stroke with points added along each line, no more than `step` apart. Its own points are kept."""
    if len(stroke) < 2:
        return stroke
    pieces = []
    for a, b in zip(stroke[:-1], stroke[1:], strict=True):
        count = max(1, int(np.ceil(np.linalg.norm(b - a) / step)))
        pieces.append(a + (b - a) * np.linspace(0, 1, count, endpoint=False)[:, None])
    return np.vstack([*pieces, stroke[-1:]])


# Off the lines (step 4, box 2). A hand misses the guide lines a little, so a Tengwar training picture is
# also made taller or shorter, standing on the baseline, and raised or lowered (Mark, 2026-11-30). The
# network first trained on drawings that sat on the lines to within about 0.03 of the letter body's height,
# and read bare letters drawn 30% short only 45% right, and letters 0.2 high or low 51% to 66% right. The
# pairs that differ only in height, such as the short and long carriers, differ by 0.75, five times the
# shift. Runes don't need it: the demo fits each rune between the lines (preprocess.py).
OFF_HEIGHT = 0.15  # the drawing's size is scaled by up to this fraction either way, standing on the baseline
OFF_SHIFT = 0.15  # and it is raised or lowered by up to this many body heights
OFF_TRIES = 8  # draws of the two, until the drawing stays inside the picture's frame


def off_lines(strokes, script, rng):
    """The drawing made taller or shorter, keeping its shape and standing on the baseline, and raised or
    lowered, both evenly at random across their range. A visitor can't draw beyond the board's edges, which
    are the frame's, so a drawing moved out of the frame is moved again, up to OFF_TRIES times, and then
    left as it was. Returns a list of strokes, each a list of (x, y) tuples."""
    bottom, top = guides.frame(script)
    for _ in range(OFF_TRIES):
        scale = 1 + OFF_HEIGHT * rng.uniform(-1, 1)
        shift = OFF_SHIFT * rng.uniform(-1, 1)
        moved = [[(float(x * scale), float(y * scale + shift)) for x, y in stroke] for stroke in strokes]
        ys = [y for stroke in moved for _, y in stroke]
        if bottom <= min(ys) and max(ys) <= top:
            return moved
    return [[(float(x), float(y)) for x, y in stroke] for stroke in strokes]
