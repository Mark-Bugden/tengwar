"""The collection page's prompts, and Mark's saved drawings (step 4, box 3).

Mark draws the hand-drawn set on the collection page (demo/collect/), which runs only on his machine, under
`npm run collect`, and saves each drawing as one line of drawings/<set>/<network>.jsonl. This module makes the
page's prompts: which glyph to draw, and a model of it to show beside the board. Each set's list of prompts,
which glyph each asks for and in what order, is committed in drawings/<set>/prompts.json, so that it stays the
same while Mark draws it. `python -m tengwar.collect` adds the models and writes the prompts to data/collect/,
which git ignores, since the models are traced from the fonts, as pen matching's sources are.

**The test set** (Mark, 2026-11-30) is five drawings of each rune shape, 340, and five of each Tengwar
letter, 225. Of each letter's five, one is bare and four carry marks. Each of the 16 marks is on 12 of those
180 marked drawings, each time on a different letter. Only 12 of them carry two marks, since two are rare in
writing, and the rest one. The marks keep the generator's rules (allowed), and every letter carrying them has
room for them on the board, as some font draws it. Hyarmen and upright silme and esse carry no mark above, so
the 11 drawings of them dealt one are bare instead (NO_MARK_ABOVE). Each network's prompts come in a random
order, so that a class's drawings are spread out.

**Models** (Mark, 2026-11-30): each prompt's model is one of the class's sources, its stroke definition or one
font's glyph traced to its centre lines (generate.sources), as the training pictures start before they are
varied. A class's five prompts take its sources in a random order, round again when it has fewer than five.
A Tengwar model's marks come from the letter's font where it has them, else from their stroke definitions,
and are placed as the generator places them, unvaried. The page draws a model with the board's pen, on its
own guide lines beside the board, never under it, so that Mark's drawings aren't traced.
"""

import collections
import itertools
import json
import sys
from functools import cache

import numpy as np

from . import generate, marks, paths, reference, strokes, vary

SETS = ("test", "finetune")
NETWORKS = ("runes", "tengwar")
POSITIONS = list(marks.SLOTS)  # above, bar_above, hook_above, bar_below, below, hook
SLOTS = ("above", "below", "inside", "hook")

PER_CLASS = 5  # drawings of each rune shape and each Tengwar letter in the test set
MARKED = 4  # of each letter's five, the drawings that carry marks
# How many marked drawings carry each mark, each on a different letter, and how many of the 180 carry two
# marks rather than one: two marks on a letter are rare in writing (Mark, 2026-11-30). The 16 marks, each on
# MARK_TIMES drawings, fill the 180 drawings with DOUBLES to spare.
MARK_TIMES = 12
DOUBLES = 12
TRIES = 200  # random tries at dealing the marks onto the letters' drawings

# Letters that never carry a mark above, with the bar or the hook above, in the hand-drawn set: writers turn
# silme and esse upside down, as silme nuquerna and esse nuquerna, to make room for one, and hyarmen seldom
# takes one (Mark, 2026-11-30). A drawing of one dealt a mark above is drawn without it.
NO_MARK_ABOVE = {"hyarmen", "silme", "esse"}

# Sources never shown as a model: Constructium's hook above is a small wave whose wiggles are thinner than the
# pen, so drawn with the pen it is a lumpy, wavering bar (Mark, 2026-11-30). A model shows another font's.
NOT_MODELS = {("hook_above", "Constructium (definition)")}
MODEL_SIZES = (1, 0.85, 0.7, 0.55)  # how big a model's marks may be drawn, tried in turn until they fit


def label(letter, marks_):
    """A Tengwar drawing's label: the letter, and the mark in each position, None where there's none."""
    return {"letter": letter, **{position: marks_.get(position) for position in POSITIONS}}


def marks_of(label_):
    """The marks in a Tengwar label, as {position: mark}."""
    return {position: label_[position] for position in POSITIONS if label_[position]}


def allowed(letter, marks_):
    """Whether a letter may carry these marks, {position: mark}, by the generator's rules: the s-hook only on
    the letters that carry it, and not with a mark below, where it hangs; and never the bar and the hook above
    together."""
    if "hook" in marks_ and (letter not in marks.HOOK_LETTERS or {"bar_below", "below"} & marks_.keys()):
        return False
    return not {"bar_above", "hook_above"} <= marks_.keys()


def without_marks_above(label_):
    """A Tengwar label with any mark above taken off, if its letter is in NO_MARK_ABOVE."""
    if label_["letter"] not in NO_MARK_ABOVE:
        return label_
    return {**label_, **{position: None for position in POSITIONS if marks.SLOTS[position] == "above"}}


def deal(letters, rng, fits):
    """One random try at dealing the marks onto the letters' marked drawings. Returns [(letter, {position:
    mark})], MARKED for each letter, or None if it got stuck.

    The marks that don't go above are dealt first, and each drawing that carries two marks gets one of them
    before any drawing gets a second, since no drawing carries two marks above. The marks above then fill the
    rest, one to each drawing."""
    positions = marks.positions()
    drawings = [(letter, {}) for letter in letters for _ in range(MARKED)]
    sizes = [1] * len(drawings)
    for i in rng.choice(len(drawings), DOUBLES, replace=False):
        sizes[i] = 2
    below = [name for name in positions if positions[name] != "above" for _ in range(MARK_TIMES)]
    above = [name for name in positions if positions[name] == "above" for _ in range(MARK_TIMES)]
    deck = [below[i] for i in rng.permutation(len(below))] + [above[i] for i in rng.permutation(len(above))]
    on = {name: set() for name in positions}  # the letters each mark is already on
    for name in deck:
        position = positions[name]
        open_ = [
            i
            for i, (letter, carried) in enumerate(drawings)
            if len(carried) < sizes[i]
            and position not in carried
            and letter not in on[name]
            and allowed(letter, {**carried, position: name})
            and fits(letter, {**carried, position: name})
        ]
        empty_doubles = [i for i in open_ if sizes[i] == 2 and not drawings[i][1]]
        if position != "above" and empty_doubles:
            open_ = empty_doubles
        if not open_:
            return None
        letter, carried = drawings[open_[rng.integers(len(open_))]]
        carried[position] = name
        on[name].add(letter)
    return drawings


def tengwar_labels(rng, fits):
    """The test set's Tengwar labels: for each letter, one bare and MARKED carrying marks. `fits(letter,
    marks_)` says whether a letter has room for marks on the board."""
    letters = [row["class"] for row in reference.tengwar_letters()]
    for _ in range(TRIES):
        drawings = deal(letters, rng, fits)
        if drawings is not None:
            break
    else:
        raise RuntimeError(f"no way found to deal the marks in {TRIES} tries")
    marked = {}
    for letter, carried in drawings:
        marked.setdefault(letter, []).append(label(letter, carried))
    return [item for letter in letters for item in [label(letter, {}), *marked[letter]]]


def font_of(source):
    """The font a source comes from: its label without "(definition)"."""
    return source.label.split(" (")[0]


def tengwar_model(letter, marks_, source, tidy=True):
    """A model of a letter carrying marks, {position: mark}, from one of the letter's sources: each mark from
    the same font where it has one, else from its stroke definition, placed as the generator places it,
    unvaried, at the font's own places where it has them. Returns the strokes and {"letter": source label,
    position: source label}, or None if a mark has no room.

    `tidy` passes over the sources in NOT_MODELS, and smooths a curl as the training pictures' are, since the
    traces of Constructium's bold curls wobble. A tidied mark can be bigger, and have no room where the mark
    as traced has, so then each mark's other sources are tried in turn, and then all the marks made smaller,
    down to MODEL_SIZES' least: Tengwar Formal CSUR's and FreeMonoTengwar's hooks above are four times as tall
    as Constructium's, and with a curl above them they run off the board even on osse."""
    font = font_of(source)
    choices = []
    for position, name in marks_.items():
        options = generate.sources("tengwar", name)
        if position == "hook":
            form = strokes.unicode_name(marks.hook_form(letter))
            options = [s for s in options if s.char == form] or options
        if tidy:
            options = [s for s in options if (name, s.label) not in NOT_MODELS]
        first = next((s for s in options if font_of(s) == font), options[0])
        choices.append([first, *(s for s in options if s is not first)] if tidy else [first])
    every = {slot: marks.places().get((letter, slot), []) for slot in SLOTS}
    own = {slot: [p for p in places if p.font == font] or places for slot, places in every.items()}
    for size, picked in itertools.product(MODEL_SIZES if tidy else (1,), itertools.product(*choices)):
        used = {"letter": source, **dict(zip(marks_, picked, strict=True))}
        placed = {}
        for position, name in marks_.items():
            placed[position] = marks.resized(used[position].strokes, size)
            if tidy and name in generate.CURLS:
                rng = generate.random("collect", name, used[position].label)
                curl = generate.CURLS[name]
                placed[position] = vary.vary(placed[position], "tengwar", rng, 0, on_lines=False, curl=curl)
        hook_end = None
        if "hook" in used:
            ends = [s[i] for s in used["hook"].strokes for i in (0, -1)]
            hook_end = np.array(max(ends, key=lambda p: p[1]))
        for places in (own, every):
            rng = generate.random("collect", letter, *sorted(marks_.values()), source.label)
            drawn, left_out = marks.composed(
                letter, source.strokes, placed, rng, amount=0, places_=places, hook_end=hook_end
            )
            if not left_out:
                return drawn, {key: s.label for key, s in used.items()}
    return None


@cache
def _fits(letter, marks_):
    sources = generate.sources("tengwar", letter)
    return any(tengwar_model(letter, dict(marks_), s, tidy=False) for s in sources)


def fits(letter, marks_):
    """Whether some font's letter has room on the board for these marks."""
    return _fits(letter, tuple(sorted(marks_.items())))


def centred(drawn):
    """Strokes moved across so that the middle of their ink is at 0, rounded to a thousandth."""
    xs = [x for stroke in drawn for x, _ in stroke]
    middle = (min(xs) + max(xs)) / 2
    return [[[round(float(x) - middle, 3), round(float(y), 3)] for x, y in stroke] for stroke in drawn]


def dealt(set_):
    """A new list of a set's prompts, labels only: {"set", "runes": [{id, label}], "tengwar": [...]}, each
    network's in a random order, numbered in the order the page asks for them."""
    if set_ != "test":
        raise ValueError(f"only the test set's prompts are decided, not {set_!r}'s")
    result = {"set": set_}
    for network in NETWORKS:
        rng = generate.random("collect", set_, network)
        if network == "runes":
            labels = [row["class"] for row in reference.runes() for _ in range(PER_CLASS)]
        else:
            labels = [without_marks_above(item) for item in tengwar_labels(rng, fits)]
        result[network] = [{"id": i, "label": labels[j]} for i, j in enumerate(rng.permutation(len(labels)))]
    return result


def listing_path(set_):
    return paths.DRAWINGS / set_ / "prompts.json"


def listed(set_):
    """A set's prompts, labels only: the list committed in drawings/<set>/prompts.json, or a new one if there
    is none yet. The list is committed so that it stays the same while Mark draws it, whatever changes in the
    generator: leaving out one font's trace of the hook above changed which marks had room on which letters,
    and so the whole list (2026-11-30)."""
    path = listing_path(set_)
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return dealt(set_)


def dumped(listing):
    """A list of prompts as JSON, one prompt to a line, so that a change to it shows clearly in git."""
    blocks = []
    for network in NETWORKS:
        rows = ",\n".join(f"  {json.dumps(prompt, ensure_ascii=False)}" for prompt in listing[network])
        blocks.append(f'"{network}": [\n{rows}\n]')
    return f'{{"set": {json.dumps(listing["set"])},\n' + ",\n".join(blocks) + "}\n"


def with_models(listing):
    """The prompts with a model each: {id, label, model, strokes}. A class's prompts take its sources in a
    random order, round again when it has fewer than PER_CLASS, and a Tengwar prompt passes over any source of
    its letter that has no room for its marks, tidied if any has room for them so, else as traced."""
    result = {"set": listing["set"]}
    for network in NETWORKS:
        rng = generate.random("collect", listing["set"], network, "models")
        orders, turns, made = {}, collections.Counter(), []
        for prompt in listing[network]:
            label_ = prompt["label"]
            name = label_ if network == "runes" else label_["letter"]
            options = generate.sources(network, name)
            if name not in orders:
                orders[name] = rng.permutation(len(options))
            turn = turns[name]
            turns[name] += 1
            in_turn = [options[orders[name][(turn + step) % len(options)]] for step in range(len(options))]
            if network == "runes":
                drawn, model = in_turn[0].strokes, in_turn[0].label
            else:
                carried = marks_of(label_)
                tries = (tengwar_model(name, carried, s, tidy) for tidy in (True, False) for s in in_turn)
                drawn, model = next((found for found in tries if found), (None, None))
                if drawn is None:
                    raise ValueError(f"no source of {name} has room for prompt {prompt['id']}'s marks")
            made.append({**prompt, "model": model, "strokes": centred(drawn)})
        result[network] = made
    return result


def prompts(set_="test"):
    """The collection page's prompts for one set: {"set", "runes": [...], "tengwar": [...]}, each prompt
    {id, label, model, strokes}, numbered in the order the page asks for them."""
    return with_models(listed(set_))


def drawings(set_, network):
    """Mark's saved drawings of one set for one network, in the order he drew them, as the collection page
    saved them: {set, network, prompt, label, model, strokes, pointer, board, drawn}."""
    path = paths.DRAWINGS / set_ / f"{network}.jsonl"
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    set_ = args[0] if args else "test"
    listing = listed(set_)
    path = listing_path(set_)
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(dumped(listing), encoding="utf-8")
        print(f"wrote {path.relative_to(paths.ROOT)}: commit it before drawing")
    made = with_models(listing)
    paths.COLLECT.mkdir(parents=True, exist_ok=True)
    out = paths.COLLECT / f"{set_}.json"
    out.write_text(json.dumps(made, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    counts = f"{len(made['runes'])} rune and {len(made['tengwar'])} Tengwar prompts"
    print(f"wrote {out.relative_to(paths.ROOT)}: {counts}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
