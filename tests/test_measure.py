"""Checks on scoring the networks on Mark's hand-drawn test set (measure.py), with made-up outputs, since the
networks themselves are made by training and git ignores them."""

import numpy as np
import pytest

from tengwar import dataset, measure, preprocess, train

RUNES = dataset.heads("runes")
TENGWAR = dataset.heads("tengwar")


def one_hot(classes, count):
    """Logits that pick `classes`, one row each."""
    logits = np.zeros((len(classes), count))
    logits[np.arange(len(classes)), classes] = 1
    return logits


def test_a_drawings_label_becomes_each_heads_class():
    runes = measure.labels([{"label": "certh_02"}, {"label": "rune_k"}], RUNES)
    assert [RUNES["shape"][i] for i in runes["shape"]] == ["certh_02", "rune_k"]
    label = {"letter": "tinco", "above": "acute", "bar_above": None, "hook_above": None}
    label |= {"bar_below": None, "below": "two_dots_below", "hook": None}
    tengwar = measure.labels([{"label": label}], TENGWAR)
    assert {head: TENGWAR[head][i[0]] for head, i in tengwar.items()} == {
        "letter": "tinco",
        "above": "acute",
        "bar_above": dataset.NONE,
        "hook_above": dataset.NONE,
        "bar_below": dataset.NONE,
        "below": "two_dots_below",
        "hook": dataset.NONE,
    }


def test_the_interval_holds_the_accuracy_and_narrows_with_more_drawings():
    low, high = measure.interval(0.9, 100)
    assert low == pytest.approx(0.826, abs=0.001) and high == pytest.approx(0.945, abs=0.001)
    assert measure.interval(1.0, 50)[1] == pytest.approx(1.0)
    assert 0 < measure.interval(1.0, 50)[0] < 1
    wide, narrow = measure.interval(0.9, 50), measure.interval(0.9, 500)
    assert narrow[1] - narrow[0] < wide[1] - wide[0]


def test_runes_are_scored_overall_and_within_each_rune_system():
    names = RUNES["shape"]
    hobbit = [names.index(row["class"]) for row in train.SYSTEMS["hobbit"]()]
    erebor_only = next(i for i in range(len(names)) if i not in hobbit)
    truth = {"shape": np.array([hobbit[0], hobbit[1]])}
    # The first drawing is read as a certh The Hobbit doesn't use, but within its system it is read right.
    logits = one_hot([erebor_only, hobbit[1]], len(names))
    logits[0, hobbit[0]] = 0.5
    result = measure.scores("runes", RUNES, {"shape": logits}, truth)
    assert result["shape"]["accuracy"] == 0.5
    assert result["hobbit"]["accuracy"] == 1.0
    assert result["shape"]["most_wrong"] == [(names[hobbit[0]], 1)]


def test_tengwar_are_scored_whole_with_and_without_the_hook_above():
    truth = {head: np.zeros(4, dtype=int) for head in TENGWAR}
    truth["above"] = np.array([1, 0, 0, 2])
    truth["hook_above"] = np.array([0, 1, 0, 0])
    logits = {head: one_hot(truth[head], len(names)) for head, names in TENGWAR.items()}
    logits["hook_above"] = one_hot([0, 0, 0, 0], 2)  # the hook above, on drawing 1, read as none
    logits["above"] = one_hot([1, 0, 3, 2], len(TENGWAR["above"]))  # a mark read on drawing 2, which has none
    result = measure.scores("tengwar", TENGWAR, logits, truth)
    assert result["whole"]["accuracy"] == 0.5
    assert result["whole_without_hook_above"]["accuracy"] == 0.75
    assert result["above"]["carried"]["accuracy"] == 1.0 and result["above"]["carried"]["drawings"] == 2
    assert result["above"]["seen_where_none"] == 1
    assert result["letter"]["bare"]["drawings"] == 1 and result["letter"]["marked"]["drawings"] == 3


def test_a_rune_is_fitted_to_the_lines_from_the_height_given():
    short = [[[0.0, 0.1], [0.0, 0.5]]]  # 0.4 of the rune's height
    assert preprocess.fitted(short, "runes") == short
    assert preprocess.fitted(short, "runes", fit_from=0.35) == [[[0.0, 0.0], [0.0, 1.0]]]
