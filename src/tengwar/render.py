"""Drawing glyphs as the network sees them: a 48×48 picture of the strip of the board between the frame's
bottom and top, with the glyph centred across it. Ink is 1 and paper 0.

Strokes are drawn with an even pen with round ends and joins, at eight times the size and then shrunk,
so the edges are smooth as on the board.
"""

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

from . import guides

SUPERSAMPLE = 8


def scale(script, size=guides.SIZE):
    """Pixels per board unit."""
    bottom, top = guides.frame(script)
    return size / (top - bottom)


def centre_x(strokes, size, pixels_per_unit):
    """The x offset, in pixels, that centres the strokes' ink across the picture."""
    xs = [x for stroke in strokes for x, _ in stroke]
    return size / 2 - (min(xs) + max(xs)) / 2 * pixels_per_unit


def draw(strokes, script, pen, size=guides.SIZE, offset=None):
    """The strokes, each a list of (x, y) points in board units, drawn with a pen `pen` pixels wide."""
    k = scale(script, size)
    top = guides.frame(script)[1]
    if offset is None:
        offset = centre_x(strokes, size, k)
    big = size * SUPERSAMPLE
    image = Image.new("L", (big, big), 0)
    canvas = ImageDraw.Draw(image)
    radius = pen * SUPERSAMPLE / 2
    for stroke in strokes:
        points = [((offset + x * k) * SUPERSAMPLE, (top - y) * k * SUPERSAMPLE) for x, y in stroke]
        if len(points) > 1:
            canvas.line(points, fill=255, width=max(1, round(2 * radius)))
        for px, py in points:
            canvas.ellipse([px - radius, py - radius, px + radius, py + radius], fill=255)
    return np.asarray(image.resize((size, size), Image.Resampling.BOX), dtype=np.float32) / 255


def draw_font(font, codepoint, lines, script, size=guides.SIZE, supersample=4, offset=None, stretch=True):
    """The font's glyph, filled, on the board's lines: mapped zone by zone as the strokes are, unless
    `stretch` is false, as for a mark.

    `lines` are the font's own lines (guides.font_lines). Returns the picture and the x offset used.
    """
    k = scale(script, size) * supersample
    big = size * supersample
    # Render the glyph finely, then sample it at each pixel's place in font units.
    fine = 4 * k / lines.unit
    mask, (ox, oy) = font.mask(codepoint, fine)
    bottom, top = guides.frame(script)
    rows = top - (np.arange(big) + 0.5) / k  # board y of each pixel row
    font_y = lines.to_font_y(rows, stretch)
    xmin, _, xmax, _ = font.bounds(codepoint)
    if offset is None:
        offset = size / 2 - (xmin + xmax) / 2 / lines.unit * k / supersample
    cols = ((np.arange(big) + 0.5) / supersample - offset) / (k / supersample) * lines.unit  # font x
    grid_rows = oy - font_y * fine
    grid_cols = ox + cols * fine
    rr, cc = np.meshgrid(grid_rows, grid_cols, indexing="ij")
    image = ndimage.map_coordinates(mask.astype(np.float32), [rr - 0.5, cc - 0.5], order=1, cval=0)
    small = image.reshape(size, supersample, size, supersample).mean(axis=(1, 3))
    return small.astype(np.float32), offset
