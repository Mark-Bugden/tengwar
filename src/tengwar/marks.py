"""Placing the Tengwar marks on their letters in code (step 2, box 5).

A training picture of a Tengwar letter may carry marks, at most one in each of the six positions (see
reference/tengwar_marks.csv). The letter and each mark are drawn from their own sources and varied as usual
(vary.py), then placed together here, and then warped as one drawing (warp.py), so the whole picture slants
alike.

**Where a mark goes** comes from the fonts. Constructium, Alco Sans and Alcarin Tengwar each record, in their
OpenType tables, a point on every letter where marks above attach and one where marks below attach, and
Alcarin also one where the s-hook attaches. These are read from the fonts when the pictures are made, as pen
matching's traces are, and never kept. The s-hook's place is Constructium's alone: it draws the hook where the
letter's width ends, at its outer bow, while Alcarin's point fits only its own letters' shapes, and on some,
such as ando, falls in the middle of the letter. Two kinds of place no font's table gives come from the
examples in the Tecendil Tengwar Handbook (Arno Gourdol, tecendil.com/tengwar-handbook): a mark in the notch
of upright silme and esse, and the bar below inside lambe (HANDBOOK_PLACES and INSIDE).

Each font's place is kept relative to the letter's ink across, and as a height on the guide lines, so it fits
the same letter drawn from any font. A picture uses one font's place, chosen at random, moved a little, and
the marks are made a little bigger or smaller. The fonts measure a place from the edge of a mark's ink, so
the mark's middle line is set half the pen's width further out, which leaves the gap between the inked
edges that the font leaves. A place that would put a mark outside the picture isn't used. Above a tall
letter or below a long one, such as silme, esse or the long carrier, there may be no room in the picture at
all: then the marks there are left out (see generate.sample_marked).

- **Above:** the mark's ink is centred across at the place, with its foot at the place's height, or higher
  if need be to clear the letter's ink beneath it by CLEAR: a place taken from one font's letter may meet a
  taller part of the same letter drawn from another. A mark goes into a notch, as on silme, if it fits
  there between the parts of the letter below and above it. When there are two marks above, the bar or the
  hook above goes next to the letter and the vowel mark above it, as Tecendil writes "ant": the three dots
  over the bar over tinco (Mark, 2026-11-29). The bar and the hook above change the consonant, so they stay
  with it; the example shows only the bar, so the hook above follows it by analogy.
- **Below:** the same, with the top of the mark's ink at the place's height, stacked downwards, in a random
  order: no source here says which of the bar and the dots below comes first, and the fonts let any mark sit
  on any other. On lambe, the bar below goes inside the letter instead, and may cross its sides.
- **Hook:** the s-hook hangs from the letter: the upper end of its source, wherever variation has moved it,
  is moved onto the point of the letter's ink nearest the place. Letters whose bow faces left take the
  hook's second form (U+E059). Only the letters with a bow, and the short carrier, carry it (HOOK_LETTERS).
"""

from dataclasses import dataclass
from functools import cache

import numpy as np

from . import guides, reference, render, strokes
from .fonts import FONTS
from .warp import densified

# The fonts whose OpenType tables say where marks go on each letter, and those whose place for the s-hook
# is used.
ANCHOR_FONTS = ["Constructium", "Alco Sans", "Alcarin Tengwar"]
HOOK_FONTS = ["Constructium"]

# The slot each position's marks go in: above the letter, below it, or hanging from it.
SLOTS = {
    "above": "above",
    "bar_above": "above",
    "hook_above": "above",
    "bar_below": "below",
    "below": "below",
    "hook": "hook",
}

# The letters that can carry the s-hook: the 30 with a bow, the primary and extended letters, as the sources
# describe it hanging from the bow, and the short carrier, on which Tolkien wrote a final s (the Tecendil
# Tengwar Handbook's sa-rince). Mark chose these on 2026-11-29: the hook's curl tells the short carrier with
# a hook from the long carrier.
HOOK_LETTERS = {
    row["class"] for row in reference.tengwar_letters() if row["group"] in ("primary", "extended")
} | {"short_carrier"}

# Places that no font's table gives, taken from the examples in the Tecendil Tengwar Handbook: a mark on
# upright silme or esse sits in the notch, above the bowl and left of the stroke that rises and curls over
# it, about a quarter of the letter body above the body's top ("this", "is").
HANDBOOK_PLACES = {
    ("silme", "above"): [("Tecendil", 0.4, 1.2)],
    ("esse", "above"): [("Tecendil", 0.4, 1.2)],
}

# A bar below goes inside lambe, not under it, as the Tecendil Tengwar Handbook writes a doubled l
# ("mallen"): at the height of Alcarin Tengwar's place for marks below lambe, which is inside the letter
# too. Across, it is centred halfway, which fits the fonts whose lambe curves back up on the right, or three
# quarters of the way, so that it runs from inside the curve out past its open side, as in the handbook.
# {letter: (the font whose height is used, the places across)}.
INSIDE = {"lambe": ("Alcarin Tengwar", (0.5, 0.75))}

# How far a mark's place is moved, typically, and how much bigger or smaller a mark is made, for amount 1.
# In board units, fractions of the letter body's height.
SHIFT_ACROSS = 0.06
SHIFT_UP = 0.04
SIZE = 0.15  # up to this fraction bigger or smaller
GAP = (0.04, 0.12)  # between the ink of two stacked marks
CLEAR = 0.1  # the least gap between a mark's ink and the letter's ink beneath or above it, as the fonts leave


@cache
def positions():
    """{mark class: position}, from reference/tengwar_marks.csv."""
    return {row["class"]: row["position"] for row in reference.tengwar_marks()}


@cache
def letters():
    """{letter class: code point}."""
    return {row["class"]: strokes.codepoint(row["ftf"]) for row in reference.tengwar_letters()}


@cache
def hook_form(letter):
    """The code point of the s-hook for a letter: U+E059 if its bow faces left, else U+E058."""
    shape = {row["class"]: row["shape"] for row in reference.tengwar_letters()}[letter]
    return 0xE059 if "on the left" in shape else 0xE058


@dataclass(frozen=True)
class Place:
    """Where a font puts a mark on a letter: `across` is the fraction of the way across the letter's ink,
    from its left edge, and `height` is a height on the guide lines, in board units. For a mark above, it is
    the foot of the mark's ink; below, its top; for the hook, the top of its ink."""

    font: str
    across: float
    height: float


def mark_slots(font):
    """For one font, {mark code point: (slot, the mark's anchor)} and {letter code point: {slot: anchor}},
    read from the OpenType mark-to-base tables. Anchors are (x, y) in font units."""
    tt = font.tt
    cmap = tt.getBestCmap()
    names = {}
    for point, name in cmap.items():
        names.setdefault(name, point)
    slot_of = {}
    for row in reference.tengwar_marks():
        for text in row["ftf"].split():
            slot_of[strokes.codepoint(text)] = SLOTS[row["position"]]
    wanted = set(letters().values())
    marks, bases = {}, {}
    for lookup in tt["GPOS"].table.LookupList.Lookup:
        kind, tables = lookup.LookupType, lookup.SubTable
        if kind == 9:
            kind, tables = tables[0].ExtensionLookupType, [t.ExtSubTable for t in tables]
        if kind != 4:
            continue
        for table in tables:
            classes = {}
            for glyph, record in zip(table.MarkCoverage.glyphs, table.MarkArray.MarkRecord, strict=True):
                point = names.get(glyph)
                if point in slot_of:
                    classes[record.Class] = slot_of[point]
                    anchor = record.MarkAnchor
                    marks.setdefault(point, (slot_of[point], (anchor.XCoordinate, anchor.YCoordinate)))
            if not classes:
                continue
            for glyph, record in zip(table.BaseCoverage.glyphs, table.BaseArray.BaseRecord, strict=True):
                point = names.get(glyph)
                if point not in wanted:
                    continue
                for index, slot in classes.items():
                    anchor = record.BaseAnchor[index]
                    if anchor is not None:
                        bases.setdefault(point, {}).setdefault(slot, (anchor.XCoordinate, anchor.YCoordinate))
    # A font with no table for the s-hook draws it after the letter, from where the letter's width ends.
    for form in (0xE058, 0xE059):
        if form in cmap and form not in marks:
            marks[form] = ("hook", (0, 0))
            for point in wanted & set(cmap):
                bases.setdefault(point, {}).setdefault("hook", (tt["hmtx"][cmap[point]][0], 0))
    return marks, bases


@cache
def places():
    """{(letter, slot): [Place, ...]}: one for each font that places that slot on that letter, with the
    handbook's places for silme and esse (HANDBOOK_PLACES), and an "inside" slot for lambe's bar below
    (INSIDE)."""
    result = {}
    for font_name in ANCHOR_FONTS:
        font = FONTS[font_name]
        lines = guides.font_lines(font, "tengwar")
        marks, bases = mark_slots(font)
        for letter, point in letters().items():
            xmin, _, xmax, _ = font.bounds(point)
            for slot, (bx, by) in bases.get(point, {}).items():
                if slot == "hook" and font_name not in HOOK_FONTS:
                    continue
                ends = []
                for mark_point, (mark_slot, (mx, my)) in marks.items():
                    if mark_slot != slot or (slot == "hook" and mark_point != hook_form(letter)):
                        continue
                    box = font.bounds(mark_point)
                    if box is None:
                        continue
                    # The mark's own reference point, in its font units: the middle of its foot above, and of
                    # its top below or for the hook.
                    y = box[1] if slot == "above" else box[3]
                    ends.append(((box[0] + box[2]) / 2 - mx, y - my))
                if not ends:
                    continue
                dx, dy = np.median(np.array(ends), axis=0)
                # The anchor is on the letter, so it maps onto the lines as the letter does; the mark keeps
                # the letter body's scale, so its offset from the anchor is scaled by the body alone.
                ax, ay = lines.to_board(bx, by)
                x, y = float(ax) + dx / lines.unit, float(ay) + dy / lines.unit
                left, right = xmin / lines.unit, xmax / lines.unit
                result.setdefault((letter, slot), []).append(Place(font_name, (x - left) / (right - left), y))
    for key, hand in HANDBOOK_PLACES.items():
        result[key] = result.get(key, []) + [Place(*place) for place in hand]
    for letter, (font_name, acrosses) in INSIDE.items():
        below = result[(letter, "below")]
        heights = [p.height for p in below if p.font == font_name]
        result[(letter, "inside")] = [Place(font_name, a, h) for h in heights for a in acrosses]
        result[(letter, "below")] = [p for p in below if p.font != font_name]
    return result


def box(drawn):
    points = np.concatenate([np.asarray(s, dtype=float).reshape(-1, 2) for s in drawn])
    return points.min(axis=0), points.max(axis=0)


def resized(drawn, factor):
    """Strokes made `factor` times bigger about the middle of their ink."""
    low, high = box(drawn)
    middle = (low + high) / 2
    return [(np.asarray(s, dtype=float).reshape(-1, 2) - middle) * factor + middle for s in drawn]


def moved(drawn, by):
    return [np.asarray(s, dtype=float).reshape(-1, 2) + by for s in drawn]


def composed(letter, letter_strokes, marks, rng, amount=1.0, places_=None, hook_end=None):
    """A letter's strokes with its marks placed on them.

    `marks` is {position: strokes}, each mark already varied, in board units at its font's size. `places_`
    is {slot: [Place, ...]} for this letter, from places() unless given. `hook_end` is where the s-hook's
    upper end was in its source, before variation; the end of the varied hook nearest it is the one that
    meets the letter. Returns one list of strokes, and the set of positions whose marks had no room in the
    picture and are left out.
    """
    if places_ is None:
        places_ = {slot: places().get((letter, slot), []) for slot in ("above", "below", "inside", "hook")}
    letter_strokes = [np.asarray(s, dtype=float).reshape(-1, 2) for s in letter_strokes]
    low, high = box(letter_strokes)
    ink = np.concatenate([densified(s, 0.02) for s in letter_strokes])
    result, left_out = list(letter_strokes), set()
    for slot in ("above", "below", "inside"):
        stack = [position for position in marks if slot_of(position, places_) == slot]
        order = rng.permutation(len(stack))
        if slot == "above":  # the bar or hook above next to the letter, then the vowel mark
            order = sorted(range(len(stack)), key=lambda i: stack[i] == "above")
        pick, across, up = (
            rng.random(),
            rng.normal(0, SHIFT_ACROSS * amount),
            rng.normal(0, SHIFT_UP * amount),
        )
        sizes = 1 + amount * SIZE * rng.uniform(-1, 1, size=len(stack))
        gaps = rng.uniform(*GAP, size=len(stack))
        if not stack or not places_.get(slot):
            continue
        drawn = [resized(marks[stack[i]], size) for i, size in zip(order, sizes, strict=True)]
        x0, x1 = low[0], high[0]
        starts = [(x0 + p.across * (x1 - x0) + across, p.height + up) for p in places_[slot]]
        placed = stacked(slot, drawn, gaps, starts, pick, ink)
        if placed is None:
            left_out.update(stack)
        else:
            result += placed
    pick, size = rng.random(), 1 + amount * SIZE * rng.uniform(-1, 1)
    if "hook" in marks and places_.get("hook"):
        options = places_["hook"]
        place = options[int(pick * len(options))]
        target = np.array([low[0] + place.across * (high[0] - low[0]), place.height])
        nearest = min(
            (nearest_point(target, s) for s in letter_strokes), key=lambda p: np.linalg.norm(p - target)
        )
        hook = resized(marks["hook"], size)
        ends = [s[i] for s in hook for i in (0, -1)]
        top = max(ends, key=lambda p: p[1]) if hook_end is None else hook_end
        result += moved(hook, nearest - min(ends, key=lambda p: np.linalg.norm(p - top)))
    return [[(float(x), float(y)) for x, y in s] for s in result], left_out


def slot_of(position, places_):
    """The slot a position's mark goes in on a letter: SLOTS, except that the bar below goes inside a
    letter that has a place inside, such as lambe."""
    if position == "bar_below" and places_.get("inside"):
        return "inside"
    return SLOTS[position]


def stacked(slot, drawn, gaps, starts, pick, ink):
    """Marks stacked above or below a letter, `drawn` in order outwards from it, their ink `gaps` apart.

    `slot` is "above", or "below" or "inside", which stack downwards. `starts` are the fonts' places as
    (across, height) in board units, already moved at random, and `pick`, from 0 to 1, chooses one of those
    that fit the picture. A place's height is moved out by half the pen, since the fonts measure from the
    edge of a mark's ink. The stack goes in the gap in the letter's `ink` (its points), in the column the
    stack covers, that holds the place's height, clearing the ink on both sides by CLEAR: a notch, as in
    silme, or the inside of lambe. Inside a letter, only the ink straight above and below the stack's middle
    counts, so a bar may cross the letter's sides. If it doesn't fit there, it goes beyond all of the
    letter's ink in that column, as above a letter's top: a place taken from one font's letter may meet a
    taller part of the same letter drawn from another. Returns the marks' strokes moved into place, or None
    if no place leaves room for the stack inside the picture.
    """
    bottom, top = guides.frame("tengwar")
    pen = guides.GUIDES["pen"] / render.scale("tengwar")
    outward = 1 if slot == "above" else -1
    boxes = [box(mark) for mark in drawn]
    # The boxes are the marks' middle lines, so two marks' ink is a pen's width nearer than their boxes.
    height = sum(b[1][1] - b[0][1] for b in boxes) + (gaps[: len(drawn) - 1] + pen).sum()
    half = max(b[1][0] - b[0][0] for b in boxes) / 2 + pen
    if slot == "inside":  # a bar inside a letter may cross its sides, as a bar below crosses a stem
        half = pen
    need = pen + CLEAR

    def start(x, y):
        """The place moved to clear the ink, and whether it lies in a gap between parts of the letter."""
        # Heights are turned so that outwards is up, the same for a stack above or below.
        y = outward * y + pen / 2
        column = outward * ink[np.abs(ink[:, 0] - x) <= half, 1]
        inner, outer = column[column <= y], column[column > y]
        if len(inner):
            y = max(y, inner.max() + need)
        if len(outer) and y + height + need > outer.min():
            return x, outward * max(y, column.max() + need), False  # no room in the gap: beyond all the ink
        return x, outward * y, len(outer) > 0

    def room(place):
        y = place[1] + outward * (height + pen / 2)
        return top - y if slot == "above" else y - bottom

    places_ = [start(x, y) for x, y in starts]
    fits = [place for place in places_ if room(place) >= 0]
    if slot == "inside":  # inside the letter if any place is, else beyond it
        fits = [place for place in fits if place[2]] or fits
    if not fits:
        return None
    x, y, _ = fits[int(pick * len(fits))]
    result = []
    for mark, (mark_low, mark_high), gap in zip(drawn, boxes, gaps, strict=True):
        edge = mark_low[1] if slot == "above" else mark_high[1]
        result += moved(mark, np.array([x - (mark_low[0] + mark_high[0]) / 2, y - edge]))
        y += outward * (mark_high[1] - mark_low[1] + pen + gap)
    return result


def nearest_point(point, stroke):
    """The point of a stroke nearest `point`."""
    if len(stroke) == 1:
        return stroke[0]
    a, b = stroke[:-1], stroke[1:]
    ab = b - a
    lengths = np.einsum("ij,ij->i", ab, ab)
    t = np.clip(np.einsum("ij,ij->i", point - a, ab) / np.where(lengths > 0, lengths, 1), 0, 1)
    candidates = a + t[:, None] * ab
    return candidates[np.argmin(np.linalg.norm(candidates - point, axis=1))]
