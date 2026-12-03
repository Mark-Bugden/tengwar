"""Checks on the collection page's prompts (collect.py) and on the drawings it saves into drawings/.

Dealing the marks onto the test set's Tengwar letters is checked with made-up rules for which marks have room,
since the real ones need the fonts; the prompts themselves are checked only where the fonts are downloaded.
"""

import collections
import datetime
import json

import numpy as np
import pytest

from tengwar import collect, generate, guides, marks, paths, reference
from tengwar.fonts import FONTS

LETTERS = [row["class"] for row in reference.tengwar_letters()]
RUNES = [row["class"] for row in reference.runes()]
MARKS = marks.positions()


def everything_fits(letter, marks_):
    return True


def no_room_below_the_long_carrier(letter, marks_):
    return not (letter == "long_carrier" and {"bar_below", "below"} & marks_.keys())


def test_marks_keep_the_generators_rules():
    assert collect.allowed("tinco", {"above": "acute", "bar_above": "bar_above"})
    assert collect.allowed("tinco", {"above": "acute", "hook": "hook"})
    assert not collect.allowed("tinco", {"hook": "hook", "below": "dot_below"})
    assert not collect.allowed("tinco", {"hook": "hook", "bar_below": "bar_below"})
    assert not collect.allowed("long_carrier", {"hook": "hook"})
    assert collect.allowed("short_carrier", {"hook": "hook"})


@pytest.mark.parametrize("fits", [everything_fits, no_room_below_the_long_carrier])
def test_each_letter_is_drawn_bare_once_and_with_marks_four_times(fits):
    labels = collect.tengwar_labels(np.random.default_rng(1), fits)
    assert len(labels) == collect.PER_CLASS * len(LETTERS) == 225
    assert [item["letter"] for item in labels] == [x for x in LETTERS for _ in range(collect.PER_CLASS)]
    for i in range(0, len(labels), collect.PER_CLASS):
        group = [collect.marks_of(item) for item in labels[i : i + collect.PER_CLASS]]
        assert group[0] == {}
        assert all(group[1:])
    for item in labels:
        carried = collect.marks_of(item)
        assert collect.allowed(item["letter"], carried)
        assert fits(item["letter"], carried)
        assert all(MARKS[name] == position for position, name in carried.items())


@pytest.mark.parametrize("fits", [everything_fits, no_room_below_the_long_carrier])
def test_each_mark_is_on_twelve_letters_and_only_marks_to_spare_make_a_second(fits):
    labels = collect.tengwar_labels(np.random.default_rng(2), fits)
    letters = collections.defaultdict(list)
    for item in labels:
        for name in collect.marks_of(item).values():
            letters[name].append(item["letter"])
    assert set(letters) == set(MARKS)
    for name, on in letters.items():
        assert len(on) == collect.MARK_TIMES, name
        assert len(set(on)) == collect.MARK_TIMES, f"{name} is on a letter twice"
    counts = collections.Counter(len(collect.marks_of(item)) for item in labels)
    assert counts == collections.Counter({0: 45, 1: 180 - collect.DOUBLES, 2: collect.DOUBLES})
    assert collect.DOUBLES == 0  # 15 marks, each on 12 drawings, fill the 180 marked drawings exactly


def test_the_marks_are_dealt_the_same_each_time():
    first = collect.tengwar_labels(np.random.default_rng(3), everything_fits)
    assert collect.tengwar_labels(np.random.default_rng(3), everything_fits) == first
    assert collect.tengwar_labels(np.random.default_rng(4), everything_fits) != first


def test_only_the_test_sets_prompts_are_decided():
    with pytest.raises(ValueError):
        collect.prompts("finetune")


def test_a_model_is_centred_across_and_rounded():
    drawn = collect.centred([[(1.0, 0.0), (2.0, 1.23456)], [(1.5, 0.5)]])
    assert drawn == [[[-0.5, 0.0], [0.5, 1.235]], [[0.0, 0.5]]]


# The test set's list of prompts, committed so that it stays the same while Mark draws it.
LISTED = json.loads(collect.listing_path("test").read_text(encoding="utf-8"))
# The Tengwar prompts that carried the hook above, which left the test set with their drawings when Mark
# removed the hook above (2026-12-03).
HOOK_ABOVE_PROMPTS = {30, 49, 62, 73, 114, 123, 139, 141, 212}


def test_the_page_reads_the_committed_list_written_a_prompt_to_a_line():
    assert collect.listed("test") == LISTED
    assert collect.listing_path("test").read_text(encoding="utf-8") == collect.dumped(LISTED)
    assert collect.dumped(LISTED).count("\n") == 5 + len(LISTED["runes"]) + len(LISTED["tengwar"])


def test_the_test_sets_prompts_are_numbered_in_the_order_they_are_asked_for():
    assert LISTED["set"] == "test"
    assert [prompt["id"] for prompt in LISTED["runes"]] == list(range(340))
    assert [prompt["id"] for prompt in LISTED["tengwar"]] == sorted(set(range(225)) - HOOK_ABOVE_PROMPTS)
    runes = [prompt["label"] for prompt in LISTED["runes"]]
    assert collections.Counter(runes) == {name: collect.PER_CLASS for name in RUNES}
    assert runes != [name for name in RUNES for _ in range(collect.PER_CLASS)]


def test_the_test_sets_tengwar_letters_carry_the_marks_mark_chose():
    labels = [prompt["label"] for prompt in LISTED["tengwar"]]
    each = collections.Counter(item["letter"] for item in labels)
    fewer = ["ampa", "esse_nuquerna", "nwalme", "calma", "hwesta", "parma", "short_carrier", "ando", "umbar"]
    assert each == {name: collect.PER_CLASS - (name in fewer) for name in LETTERS}
    bare = collections.Counter(item["letter"] for item in labels if not collect.marks_of(item))
    assert bare == {name: 1 for name in LETTERS} | {"hyarmen": 5, "silme": 4, "esse": 5}
    assert collections.Counter(len(collect.marks_of(item)) for item in labels) == {0: 56, 1: 152, 2: 8}
    letters = collections.defaultdict(list)
    for item in labels:
        carried = collect.marks_of(item)
        assert collect.allowed(item["letter"], carried)
        assert collect.without_marks_above(item) == item
        assert all(MARKS[name] == position for position, name in carried.items())
        for name in carried.values():
            letters[name].append(item["letter"])
    for name, on in letters.items():
        assert len(on) == len(set(on)), f"{name} is on a letter twice"
        assert 9 <= len(on) <= collect.MARK_TIMES, name
    assert set(letters) == set(MARKS)


def test_hyarmen_and_upright_silme_and_esse_carry_no_mark_above():
    carried = {"above": "acute", "bar_above": "bar_above", "below": "dot_below"}
    for letter in ("hyarmen", "silme", "esse"):
        assert collect.marks_of(collect.without_marks_above(collect.label(letter, carried))) == {
            "below": "dot_below"
        }
    for letter in ("silme_nuquerna", "esse_nuquerna", "yanta"):
        assert collect.marks_of(collect.without_marks_above(collect.label(letter, carried))) == carried


@pytest.fixture(scope="module")
def made():
    return collect.prompts("test")


fonts = pytest.mark.skipif(not FONTS["Alcarin Tengwar"].path.exists(), reason="the fonts aren't downloaded")


@fonts
def test_the_prompts_are_the_committed_list_with_a_model_each(made):
    for network in collect.NETWORKS:
        assert [{"id": p["id"], "label": p["label"]} for p in made[network]] == LISTED[network]


@fonts
def test_a_rune_shapes_models_take_its_sources_in_turn(made):
    models = collections.defaultdict(list)
    for prompt in made["runes"]:
        models[prompt["label"]].append(prompt["model"])
    for name, used in models.items():
        sources = [s.label for s in generate.sources("runes", name)]
        assert set(used) <= set(sources)
        assert len(set(used)) == min(len(sources), collect.PER_CLASS), name


@fonts
def test_every_tengwar_model_carries_all_its_marks_on_the_board(made):
    bottom, top = guides.frame("tengwar")
    for prompt in made["tengwar"]:
        carried = collect.marks_of(prompt["label"])
        assert set(prompt["model"]) == {"letter", *carried}
        letters = [s.label for s in generate.sources("tengwar", prompt["label"]["letter"])]
        assert prompt["model"]["letter"] in letters
        points = np.array([p for stroke in prompt["strokes"] for p in stroke])
        assert bottom <= points[:, 1].min() and points[:, 1].max() <= top
        assert points[:, 0].min() == pytest.approx(-points[:, 0].max(), abs=0.002)


# Mark's saved drawings: every file in drawings/ is one the collection page writes, and every drawing in it is
# whole. Until he draws, there are none, so the checks are also tried on made-up drawings.

POINTERS = {"mouse", "pen", "touch"}


def problems(drawing, set_, network):
    """What is wrong with one saved drawing, as a list of reasons."""
    wrong = []
    keys = {"set", "network", "prompt", "label", "model", "strokes", "pointer", "board", "drawn"}
    if set(drawing) != keys:
        return [f"its fields are {sorted(drawing)}"]
    if drawing["set"] != set_ or drawing["network"] != network:
        wrong.append("it is in the wrong file")
    if not isinstance(drawing["prompt"], int):
        wrong.append("its prompt isn't a number")
    label = drawing["label"]
    if network == "runes" and label not in RUNES:
        wrong.append(f"{label} isn't a rune shape")
    if network == "tengwar":
        if not isinstance(label, dict) or set(label) != {"letter", *collect.POSITIONS}:
            return [*wrong, f"its label is {label}"]
        if label["letter"] not in LETTERS:
            wrong.append(f"{label['letter']} isn't a letter")
        for position in collect.POSITIONS:
            if label[position] is not None and MARKS.get(label[position]) != position:
                wrong.append(f"{label[position]} isn't a mark {position}")
    strokes = drawing["strokes"]
    if not strokes or not all(stroke and all(len(point) == 2 for point in stroke) for stroke in strokes):
        wrong.append("its strokes aren't lists of points")
    if not set(drawing["pointer"]) <= POINTERS:
        wrong.append(f"it was drawn with {drawing['pointer']}")
    if len(drawing["board"]) != 2 or min(drawing["board"]) <= 0:
        wrong.append(f"its board was {drawing['board']}")
    try:
        datetime.datetime.fromisoformat(drawing["drawn"])
    except (TypeError, ValueError):
        wrong.append(f"it was drawn at {drawing['drawn']}")
    return wrong


GOOD = {
    "set": "test",
    "network": "tengwar",
    "prompt": 3,
    "label": collect.label("tinco", {"above": "acute", "hook": "hook"}),
    "model": {"letter": "Alcarin Tengwar", "above": "Alcarin Tengwar", "hook": "Constructium (definition)"},
    "strokes": [[[0.1, 0.0], [0.1, 1.0]], [[0.4, 1.3]]],
    "pointer": ["pen"],
    "board": [854, 558],
    "drawn": "2026-11-30T21:33:22.309Z",
}


def test_the_checks_on_saved_drawings_find_what_is_wrong():
    assert problems(GOOD, "test", "tengwar") == []
    assert problems(GOOD, "finetune", "tengwar")
    assert problems({**GOOD, "label": {**GOOD["label"], "below": "acute"}}, "test", "tengwar")
    assert problems({**GOOD, "label": "certh_01"}, "test", "tengwar")
    assert problems({**GOOD, "strokes": []}, "test", "tengwar")
    assert problems({**GOOD, "pointer": ["stylus"]}, "test", "tengwar")
    assert problems({**GOOD, "drawn": "yesterday"}, "test", "tengwar")
    rune = {**GOOD, "network": "runes", "label": "certh_01", "model": "Alco Sans"}
    assert problems(rune, "test", "runes") == []
    assert problems({**rune, "label": "tinco"}, "test", "runes")


def saved_files():
    """The drawings files: every .jsonl file in drawings/, not the lists of prompts."""
    return sorted(paths.DRAWINGS.glob("*/*.jsonl")) if paths.DRAWINGS.exists() else []


def test_drawings_holds_only_the_collection_pages_files():
    for path in paths.DRAWINGS.glob("**/*") if paths.DRAWINGS.exists() else []:
        if path.is_file() and path.name != "README.md":
            relative = path.relative_to(paths.DRAWINGS)
            assert len(relative.parts) == 2, relative
            assert relative.parts[0] in collect.SETS, relative
            drawn = path.suffix == ".jsonl" and path.stem in collect.NETWORKS
            assert drawn or path.name == "prompts.json", relative


@pytest.mark.parametrize("path", saved_files(), ids=lambda path: f"{path.parent.name}/{path.name}")
def test_every_saved_drawing_is_whole(path):
    set_, network = path.parent.name, path.stem
    drawings = collect.drawings(set_, network)
    for drawing in drawings:
        assert problems(drawing, set_, network) == [], drawing["prompt"]
    prompts = [drawing["prompt"] for drawing in drawings]
    assert len(prompts) == len(set(prompts)), "a prompt is drawn twice"
    for line in path.read_text(encoding="utf-8").splitlines():
        assert json.loads(line)
    if set_ == "test":
        listed = {prompt["id"]: prompt["label"] for prompt in LISTED[network]}
        assert sorted(prompts) == sorted(listed)  # every prompt drawn, once
        assert all(listed[drawing["prompt"]] == drawing["label"] for drawing in drawings)
