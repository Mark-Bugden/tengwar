"""The glyph generator: labelled 48×48 pictures of each class, drawn with the board's even pen.

A class's pictures come from two kinds of source:

- **Its stroke definition** in strokes/, traced from one font (see strokes.py).
- **Pen matching:** the same glyph in each other font that has it, thinned to its centre lines by the same
  tracer and redrawn with the same pen, so that a calligraphic font's thick and thin strokes become the
  board's even line. These traces are made when the pictures are, and never kept, so the GPL fonts, which
  are for training pictures only, add nothing to the repository.

Every source is placed on the board's guide lines by its own font's lines (see guides.py). A picture is
one source chosen at random, its strokes varied and then warped at random (see vary.py and warp.py),
drawn with the pen.
"""

import zlib
from dataclasses import dataclass
from functools import cache

import numpy as np

from . import guides, marks, reference, render, strokes, vary, warp
from .fonts import FONTS

SEED = 20261129

# How much each picture's strokes are varied: Mark chose the medium amount on 2026-11-29, from the low,
# medium and high amounts side by side on the amounts sheet.
AMOUNT = vary.AMOUNTS["medium"]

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
#
# On the samples sheet of stroke variation (2026-11-29), Mark found more to leave out: Alco Sans's certh 2,
# whose triangle doesn't close on the stem, as the font draws it; Noto Sans Runic's certh 6, whose trace
# joins the two triangles away from the stem, where the font's bold ink is thick; and BabelStone Runic's and
# Noto Sans Runic's certh 19, whose curved branches, straightened, are bent like certh 24's, where a writer
# draws a straight line.
#
# Alco Sans draws the s-hook as a long bar along the baseline, ending in a short tick, made to join the next
# letter rather than to hang from the bow, so it is left out (step 2, box 5).
#
# Alcarin Tengwar's hook above is a bar whose left end curls up and right end turns down in thin, tapering
# strokes. Its trace loses both ends and is a flat bar, the bar above's shape. Mark found it as a model on the
# collection page (2026-11-30, step 4).
SKIP = {
    ("Alcarin Tengwar", "hook_above"),
    ("Constructium", "certh_55a"),
    ("Constructium", "certh_56a"),
    ("Tengwar Formal CSUR", "breve"),
    ("FreeMonoTengwar", "arda"),
    ("Alco Sans", "certh_02"),
    ("Noto Sans Runic", "certh_06"),
    ("BabelStone Runic", "certh_19"),
    ("Noto Sans Runic", "certh_19"),
    ("Alco Sans", "hook"),
    *(("Tengwar Telcontar", row["class"]) for row in reference.tengwar_marks()),
}


@dataclass(frozen=True)
class Source:
    label: str  # for the sheets: the font, and whether this is the stroke definition
    strokes: tuple  # in board units
    char: str = ""  # the code point it was drawn from, such as "U+E058", which tells the s-hook's two forms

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
    # A stroke of two points in the same place is a fault of the trace, not a dot, which is one point. It
    # hides in the ink until stroke variation leaves a gap beside it (FreeMonoTengwar's romen and hyarmen).
    traced = [stroke for stroke in traced if len(stroke) == 1 or len({tuple(p) for p in stroke}) > 1]
    return freeze(traced), (coverage, on_ink)


def add(result, script, name, font_name, point, encoding=None, make=None):
    traced, fit = pen_matched(font_name, point, script, encoding)
    if traced is None:
        dropped.append((script, name, font_name, *fit))
        return
    result.append(Source(font_name, make(traced) if make else traced, strokes.unicode_name(point)))


@cache
def sources(script, name):
    """Every source for one class: its stroke definitions first, then pen matching from each other font."""
    definitions = strokes.load(script)[name]
    result = [
        Source(
            f"{v['font']} (definition{', serif' if v.get('serif') else ''})", freeze(v["strokes"]), v["char"]
        )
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


# The curls, and which way each turns as it rises: a right curl clockwise, a left curl anticlockwise.
CURLS = {"right_curl": -1, "double_right_curl": -1, "left_curl": 1, "double_left_curl": 1}


def is_mark(script, name):
    return script == "tengwar" and name in {row["class"] for row in reference.tengwar_marks()}


def random(*keys):
    """A random number generator seeded by SEED and `keys`, such as a class's name, so each run draws the
    same pictures."""
    return np.random.default_rng([SEED, *(zlib.crc32(str(key).encode()) for key in keys)])


def varied(source, script, name, rng, amount=AMOUNT):
    """A source's strokes, varied and then warped at random."""
    on_lines = not is_mark(script, name)
    drawn = vary.vary(source.strokes, script, rng, amount, on_lines=on_lines, curl=CURLS.get(name, 0))
    return warp.warp(drawn, script, rng, amount, on_lines=on_lines)


def sample(script, name, rng, amount=AMOUNT):
    """One picture of a class: a source chosen at random, its strokes varied and warped, drawn with the pen.
    Returns the picture and the source."""
    options = sources(script, name)
    source = options[rng.integers(len(options))]
    return render.draw(varied(source, script, name, rng, amount), script, pen(script)), source


# How often each position carries a mark in a random Tengwar picture. Step 3 sets the mix for training;
# these are for the sheets.
MARK_CHANCE = {
    "above": 0.5,
    "bar_above": 0.15,
    "hook_above": 0.1,
    "bar_below": 0.1,
    "below": 0.15,
    "hook": 0.2,
}


def random_marks(letter, rng, chance=None):
    """Random marks for a Tengwar letter: {position: mark class}, each position carrying one of its marks with
    the chance given. The s-hook goes only on letters that can carry it (marks.HOOK_LETTERS), and never with
    a mark below, since it hangs where they go. At most two marks go above, so a stack fits the picture: the
    bar and the hook above aren't drawn together."""
    chance = chance or MARK_CHANCE
    by_position = {}
    for name, position in marks.positions().items():
        by_position.setdefault(position, []).append(name)
    chosen = {}
    for position, names in by_position.items():
        hit, pick = rng.random(2)
        if hit < chance[position] and (position != "hook" or letter in marks.HOOK_LETTERS):
            chosen[position] = names[int(pick * len(names))]
    drop = "bar_above" if rng.random() < 0.5 else "hook_above"
    if "bar_above" in chosen and "hook_above" in chosen:
        del chosen[drop]
    if "hook" in chosen:  # it hangs where the marks below go
        for position in ("bar_below", "below"):
            chosen.pop(position, None)
    return chosen


# How many times a marked picture is drawn again, from fresh sources, when its marks have no room.
TRIES = 8


def sample_marked(letter, marks_, rng, amount=AMOUNT, off_lines=False):
    """One picture of a Tengwar letter carrying marks, `marks_` being {position: mark class}. The letter and
    each mark come from a source chosen at random and are varied, the marks are placed on the letter
    (marks.py), and the whole drawing is warped as one.

    Above a tall letter or below a long one there may be no room for a mark inside the picture. Then the
    picture is drawn again from fresh sources, up to TRIES times, and if there is still no room, that mark is
    left out. Returns the picture and the sources drawn, {"letter": source, position: source}, which holds
    only the marks in the picture: it is the picture's label.

    With `off_lines`, as for the training pictures, the drawing is then moved off the guide lines a little
    (warp.off_lines).
    """
    for _ in range(TRIES):
        options = sources("tengwar", letter)
        used = {"letter": options[rng.integers(len(options))]}
        letter_strokes = vary.vary(used["letter"].strokes, "tengwar", rng, amount)
        placed = {}
        for position, name in marks_.items():
            options = sources("tengwar", name)
            if position == "hook":
                form = strokes.unicode_name(marks.hook_form(letter))
                options = [s for s in options if s.char == form] or options
            used[position] = options[rng.integers(len(options))]
            curl = CURLS.get(name, 0)
            placed[position] = vary.vary(
                used[position].strokes, "tengwar", rng, amount, on_lines=False, curl=curl
            )
        hook_end = None
        if "hook" in used:
            ends = [s[i] for s in used["hook"].strokes for i in (0, -1)]
            hook_end = np.array(max(ends, key=lambda p: p[1]))
        drawn, left_out = marks.composed(letter, letter_strokes, placed, rng, amount, hook_end=hook_end)
        if not left_out:
            break
    for position in left_out:
        del used[position]
    drawn = warp.warp(drawn, "tengwar", rng, amount)
    if off_lines:
        drawn = warp.off_lines(drawn, "tengwar", rng)
    return render.draw(drawn, "tengwar", pen("tengwar")), used


def pen(script):
    """The pen's width in pixels of the 48×48 picture."""
    return guides.GUIDES["pen"]
