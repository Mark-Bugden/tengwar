"""The glyph generator: labelled 48×48 pictures of each class, drawn with the board's even pen.

A class's pictures come from two kinds of source:

- **Its stroke definition** in strokes/, traced from one font (see strokes.py).
- **Pen matching:** the same glyph in each other font that has it, thinned to its centre lines by the same
  tracer and redrawn with the same pen, so that a calligraphic font's thick and thin strokes become the
  board's even line. These traces are made when the pictures are, and never kept, so the GPL fonts, which
  are for training pictures only, add nothing to the repository.

Every source is placed on the board's guide lines by its own font's lines (see guides.py).
"""

from dataclasses import dataclass
from functools import cache

from . import guides, reference, render, strokes
from .fonts import FONTS

SEED = 20261129

# The fonts pen matching draws from, with where each keeps its runes: "cirth" for the ConScript Cirth
# code points, "runic" for Unicode's. Alco Sans's runes are Noto Sans Runic's, so they are left out.
RUNE_FONTS = [
    ("Constructium", "cirth"),
    ("Alco Sans", "cirth"),
    ("Noto Sans Runic", "runic"),
    ("BabelStone Runic", "runic"),
    ("FreeMonoTengwar", "runic"),
]
TENGWAR_FONTS = [
    "Constructium",
    "Alco Sans",
    "Alcarin Tengwar",
    "Tengwar Formal CSUR",
    "Tengwar Telcontar",
    "FreeMonoTengwar",
]

# Glyphs pen matching skips: Constructium's cirth 55a and 56a are wavy where the sources draw a short
# straight stroke, and Tengwar Telcontar draws each mark on a dotted circle. Mark chose on 2026-11-29 to
# leave out Tengwar Formal CSUR's breve, which is nearly flat where a breve should be clearly curved, and
# FreeMonoTengwar's arda, whose trace misses the top of its loop, which the fit check can't see.
SKIP = {
    ("Constructium", "certh_55a"),
    ("Constructium", "certh_56a"),
    ("Tengwar Formal CSUR", "breve"),
    ("FreeMonoTengwar", "arda"),
    *(("Tengwar Telcontar", row["class"]) for row in reference.tengwar_marks()),
}


@dataclass(frozen=True)
class Source:
    label: str  # for the sheets: the font, and whether this is the stroke definition
    strokes: tuple  # in board units

    def draw(self, script, pen):
        return render.draw([list(map(tuple, s)) for s in self.strokes], script, pen)


def freeze(strokes_):
    return tuple(tuple(tuple(p) for p in stroke) for stroke in strokes_)


# A pen-matched trace must cover this much of the glyph's own skeleton, and lie this much on its ink, or the
# source is dropped. Bold and calligraphic glyphs can defeat the tracer: a short branch is lost, or a line
# is cut across a loop. Every stroke definition traced by the tracer passes.
COVERAGE = 0.97
ON_INK = 0.97

dropped = []  # (script, class, font, coverage, on ink), for the sheets to list


@cache
def pen_matched(font_name, point, script, encoding=None):
    """The glyph traced and checked, or None if the trace doesn't follow the glyph."""
    traced, (coverage, on_ink) = strokes.trace_glyph(font_name, point, script, encoding, with_fit=True)
    if coverage < COVERAGE or on_ink < ON_INK:
        return None, (coverage, on_ink)
    return freeze(traced), (coverage, on_ink)


def add(result, script, name, font_name, point, encoding=None, make=None):
    traced, fit = pen_matched(font_name, point, script, encoding)
    if traced is None:
        dropped.append((script, name, font_name, *fit))
        return
    result.append(Source(font_name, make(traced) if make else traced))


@cache
def sources(script, name):
    """Every source for one class: its stroke definitions first, then pen matching from each other font."""
    definitions = strokes.load(script)[name]
    result = [
        Source(f"{v['font']} (definition{', serif' if v.get('serif') else ''})", freeze(v["strokes"]))
        for v in definitions
    ]
    traced_from = {v["font"] for v in definitions}
    if script == "runes":
        row = {r["class"]: r for r in reference.runes()}[name]
        for font_name, encoding in RUNE_FONTS:
            text = row[encoding]
            if not text or font_name in traced_from or (font_name, name) in SKIP:
                continue
            point = strokes.codepoint(text) if encoding == "cirth" else ord(text)
            if FONTS[font_name].has(point):
                add(result, script, name, font_name, point, encoding)
        return tuple(result)
    marks = {r["class"]: r for r in reference.tengwar_marks()}
    letters = {r["class"]: r for r in reference.tengwar_letters()}
    for font_name in TENGWAR_FONTS:
        if font_name in traced_from or (font_name, name) in SKIP:
            continue
        font = FONTS[font_name]
        if name in strokes.DOUBLED:
            # Two of the font's single marks, placed as the definition places its pair.
            single = strokes.DOUBLED[name]
            point = strokes.codepoint(marks[single]["ftf"])
            if (font_name, single) in SKIP or not font.has(point):
                continue
            add(result, script, name, font_name, point, make=lambda t: pair_like(t, definitions[0]))
            continue
        texts = marks[name]["ftf"].split() if name in marks else [letters[name]["ftf"]]
        for text in texts:
            point = strokes.codepoint(text)
            if font.has(point) and font.bounds(point):
                add(result, script, name, font_name, point)
    return tuple(result)


def pair_like(single, definition):
    """A doubled mark made of two copies of `single`, at the places the definition's two halves have."""
    halves = definition["strokes"]
    half = len(halves) // 2
    centres = []
    for part in (halves[:half], halves[half:]):
        xs = [x for stroke in part for x, _ in stroke]
        centres.append((min(xs) + max(xs)) / 2)
    xs = [x for stroke in single for x, _ in stroke]
    middle = (min(xs) + max(xs)) / 2
    return tuple(tuple((x - middle + c, y) for x, y in stroke) for c in centres for stroke in single)


def classes(script):
    return list(strokes.load(script))


def pen(script):
    """The pen's width in pixels of the 48×48 picture."""
    return guides.GUIDES["pen"]
