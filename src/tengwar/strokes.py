"""The stroke definitions: every class as pen strokes traced from a font, kept in strokes/.

`uv run python -m tengwar.strokes` traces them again from the fonts and rewrites strokes/runes.json and
strokes/tengwar.json. Coordinates are in board units on the guide lines (see guides.py), with x from the
font's own origin, which the renderer ignores when it centres a glyph.
"""

import json
import sys
from functools import cache

import numpy as np
from scipy import ndimage

from . import guides, paths, reference, trace
from .fonts import FONTS

TRACE_SIZE = 300  # pixels per board unit when tracing
TOLERANCE = 0.008  # how far, in board units, a traced stroke may stray from the font's centre line

# Where each class is traced from. Constructium has every certh and every Tengwar letter and mark, in thin
# even strokes, which trace cleanly. Its cirth 55a and 56a are wavy where the sources draw a short
# straight stroke, so those come from Alco Sans, and it has no runes, so the four runes with no certh of
# the same shape come from Noto Sans Runic.
RUNE_SOURCES = {"certh_55a": "Alco Sans", "certh_56a": "Alco Sans"}
RUNE_DEFAULT = "Constructium"
RUNIC_FONT = "Noto Sans Runic"
TENGWAR_FONT = "Constructium"

# Noto Sans Runic's strokes are bold, and three of its runes have hooks or steps hardly longer than a stroke
# is wide, which the tracer cannot follow. These are traced by hand from the glyphs' outlines instead: each
# stroke's centre is midway between its two edges, and each corner is where the centre lines of its two
# strokes cross. In board units.
BY_HAND = {
    "rune_k": [[[0.199, 0.0], [0.199, 1.0]], [[0.199, 0.401], [0.421, 0.513], [0.639, 0.0]]],
    "rune_yr": [[[0.199, 0.0], [0.199, 1.0], [0.766, 0.0]], [[0.43, 0.0], [0.43, 0.258]]],
    "rune_eoh": [[[0.081, 0.183], [0.356, 0.02], [0.356, 0.98], [0.63, 0.819]]],
}

# Constructium's yanta and hyarmen have a serif at the foot of the right leg, long enough for the tracer to
# take it for a stroke. Writers draw these letters both with and without it, so each has two variants:
# without the serif, the straight level stroke on the baseline, and with it (Mark, 2026-11-29).
SERIFS = {"yanta", "hyarmen"}


def is_serif(stroke):
    (x0, y0), (x1, y1) = stroke[0], stroke[-1]
    return len(stroke) == 2 and abs(y1 - y0) < 0.02 and max(abs(y0), abs(y1)) < 0.1 and abs(x1 - x0) < 0.5


# The doubled marks are drawn as two single marks, side by side, as the Free Tengwar Font Project treats
# them; the gap between the two is measured from Constructium's doubled glyph.
DOUBLED = {"double_acute": "acute", "double_right_curl": "right_curl", "double_left_curl": "left_curl"}


def codepoint(text):
    return int(text[2:], 16)


def unicode_name(point):
    return f"U+{point:04X}"


@cache
def stroke_width(font_name, script, encoding=None):
    """The font's stroke width in font units, measured on its single stem (runes) or on tinco (Tengwar)."""
    font = FONTS[font_name]
    lines = guides.font_lines(font, script, encoding)
    letters, runes = guides.reference_glyphs()
    if script == "tengwar":
        point = letters["tinco"]
    else:
        stem = runes["certh_39"]
        point = codepoint(stem["cirth"]) if encoding == "cirth" else ord(stem["runic"])
    scale = TRACE_SIZE / lines.unit
    mask, _ = font.mask(point, scale)
    return trace.stroke_width(mask) / scale


@cache
def mark_points():
    return {codepoint(text) for row in reference.tengwar_marks() for text in row["ftf"].split()}


def is_mark(point):
    return point in mark_points()


def trace_glyph(font_name, point, script, encoding=None, with_fit=False):
    """A glyph's strokes in board units, rounded to a thousandth.

    With `with_fit`, also how well they follow the glyph: trace.fit's coverage and on-ink fractions.
    """
    font = FONTS[font_name]
    lines = guides.font_lines(font, script, encoding)
    scale = TRACE_SIZE / lines.unit
    mask, (ox, oy) = font.mask(point, scale)
    width = stroke_width(font_name, script, encoding) * scale
    traced = trace.trace(mask, width, TOLERANCE * TRACE_SIZE, straight=script == "runes")
    result = []
    for stroke in traced:
        points = np.array(stroke) + 0.5  # pixel centres
        x, y = lines.to_board(
            (points[:, 0] - ox) / scale, (oy - points[:, 1]) / scale, stretch=not is_mark(point)
        )
        result.append([[round(float(a), 3), round(float(b), 3)] for a, b in zip(x, y, strict=True)])
    if with_fit:
        return result, trace.fit(mask, traced, width)
    return result


def trace_runes():
    glyphs = {}
    for row in reference.runes():
        name = row["class"]
        if row["cirth"]:
            font, point, encoding = RUNE_SOURCES.get(name, RUNE_DEFAULT), codepoint(row["cirth"]), "cirth"
        else:
            font, point, encoding = RUNIC_FONT, ord(row["runic"]), "runic"
        if name in BY_HAND:
            glyphs[name] = [
                {"font": font, "char": unicode_name(point), "by_hand": True, "strokes": BY_HAND[name]}
            ]
            continue
        strokes = trace_glyph(font, point, "runes", encoding)
        glyphs[name] = [{"font": font, "char": unicode_name(point), "strokes": strokes}]
    return glyphs


def trace_tengwar():
    glyphs = {}
    for row in reference.tengwar_letters():
        point = codepoint(row["ftf"])
        strokes = trace_glyph(TENGWAR_FONT, point, "tengwar")
        variant = {"font": TENGWAR_FONT, "char": unicode_name(point)}
        if row["class"] in SERIFS:
            plain = [stroke for stroke in strokes if not is_serif(stroke)]
            with_serif = {**variant, "serif": True, "strokes": strokes}
            glyphs[row["class"]] = [{**variant, "strokes": plain}, with_serif]
            continue
        glyphs[row["class"]] = [{**variant, "strokes": strokes}]
    marks = {row["class"]: row for row in reference.tengwar_marks()}
    for name, row in marks.items():
        if name in DOUBLED:
            continue
        glyphs[name] = []
        for text in row["ftf"].split():
            strokes = trace_glyph(TENGWAR_FONT, codepoint(text), "tengwar")
            glyphs[name].append({"font": TENGWAR_FONT, "char": text, "strokes": strokes})
    for name, single in DOUBLED.items():
        left, right = doubled_halves(codepoint(marks[name]["ftf"]))
        strokes = glyphs[single][0]["strokes"]
        xs = [x for stroke in strokes for x, _ in stroke]
        middle = (min(xs) + max(xs)) / 2
        pair = [
            [[round(x - middle + centre, 3), y] for x, y in stroke]
            for centre in (left, right)
            for stroke in strokes
        ]
        glyphs[name] = [{"font": TENGWAR_FONT, "char": marks[name]["ftf"], "pair": single, "strokes": pair}]
    return glyphs


def doubled_halves(point):
    """Where the two halves of one of Constructium's doubled marks are centred across, in board units."""
    font = FONTS[TENGWAR_FONT]
    lines = guides.font_lines(font, "tengwar")
    scale = TRACE_SIZE / lines.unit
    mask, (ox, _) = font.mask(point, scale)
    labels, count = ndimage.label(mask, structure=np.ones((3, 3)))
    halves = []
    for index in range(1, count + 1):
        cols = np.nonzero(labels == index)[1]
        halves.append((cols.min() + cols.max() + 1) / 2)
    halves = sorted(halves)
    return [round(float(c - ox) / scale / lines.unit, 3) for c in (halves[0], halves[-1])]


def load(script):
    """The stroke definitions for "runes" or "tengwar": {class: [variant, ...]}."""
    with open(paths.STROKES / f"{script}.json", encoding="utf-8") as file:
        return json.load(file)["glyphs"]


ABOUT = {
    "runes": "The rune network's classes as pen strokes, traced from fonts. Units: the rune's height, "
    "with y up from the baseline. See strokes/README.md.",
    "tengwar": "The Tengwar network's letters and marks as pen strokes, traced from fonts. Units: the "
    "letter body's height, with y up from the baseline. See strokes/README.md.",
}


def dump(script, glyphs):
    """Write the definitions with one stroke to a line, so a diff shows which strokes changed."""
    lines = ["{", f'  "about": {json.dumps(ABOUT[script])},', '  "glyphs": {']
    names = list(glyphs)
    for i, name in enumerate(names):
        lines.append(f"    {json.dumps(name)}: [")
        for j, variant in enumerate(glyphs[name]):
            fields = ", ".join(
                f"{json.dumps(k)}: {json.dumps(v)}" for k, v in variant.items() if k != "strokes"
            )
            lines.append(f'      {{{fields}, "strokes": [')
            for k, stroke in enumerate(variant["strokes"]):
                comma = "," if k < len(variant["strokes"]) - 1 else ""
                lines.append(f"        {json.dumps(stroke, separators=(', ', ': '))}{comma}")
            lines.append("      ]}" + ("," if j < len(glyphs[name]) - 1 else ""))
        lines.append("    ]" + ("," if i < len(names) - 1 else ""))
    lines += ["  }", "}", ""]
    paths.STROKES.mkdir(exist_ok=True)
    (paths.STROKES / f"{script}.json").write_text("\n".join(lines), encoding="utf-8")


def main():
    dump("runes", trace_runes())
    dump("tengwar", trace_tengwar())
    for script in ("runes", "tengwar"):
        glyphs = load(script)
        count = sum(len(v["strokes"]) for variants in glyphs.values() for v in variants)
        print(f"{script}: {len(glyphs)} classes, {count} strokes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
