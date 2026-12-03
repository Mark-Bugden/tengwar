"""Turning a drawing on the board into the network's picture, as the demo does (demo/src/picture.js).

A drawing is strokes in board units, as the board records them. Its picture shows the strip of the board
between the frame's bottom and top, centred across on the drawing (render.draw), so its size and height
come from the guide lines.

Runes are first sized by their ink: a rune at least FIT_FROM of the rune's height is stretched or shrunk,
keeping its shape, so that its lowest point is on the foot line and its highest on the top line. The rune
network trained on runes that touch both lines, give or take 3% of their height, and read one drawn 15%
short only 80% right; fitted, it reads runes drawn short, tall, high or low 99.3% to 99.7% right. A
shorter drawing is left as it is, so that cirth 55a and 56a, each a short stroke, stay short (Mark,
2026-11-30). FIT_FROM was 0.6 until Mark's drawings showed runes drawn a little short of it read wrong, and is
0.45, above the tallest 55a or 56a he drew, 0.36 (Mark, 2026-12-03). Tengwar keep their place on the
lines.
"""

import numpy as np

from . import generate, guides, render

# The least height, in rune heights, of a rune that is fitted between the lines.
FIT_FROM = guides.GUIDES["runes"]["fit_from"]


def fitted(strokes, script, fit_from=FIT_FROM):
    """The strokes as the picture shows them: a rune at least `fit_from` tall fitted between the lines."""
    if script != "runes":
        return strokes
    ys = [y for stroke in strokes for _, y in stroke]
    if not ys or max(ys) - min(ys) < fit_from:
        return strokes
    low, scale = min(ys), 1 / (max(ys) - min(ys))
    return [[[x * scale, (y - low) * scale] for x, y in stroke] for stroke in strokes]


def picture(strokes, script, fit_from=FIT_FROM):
    """The network's 48×48 picture of a drawing on the board, ink 1 and paper 0. An empty board is blank.
    `fit_from` is for trying another threshold for fitting runes; the demo uses FIT_FROM."""
    if not any(strokes):
        return np.zeros((guides.SIZE, guides.SIZE), dtype=np.float32)
    return render.draw(fitted(strokes, script, fit_from), script, generate.pen(script))
