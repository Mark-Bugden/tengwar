"""Checks on counting the mix-ups within look-alike pairs (lookalikes.py), with made-up answers, since the
networks and their pictures are made by training and git ignores them."""

import numpy as np

from tengwar import dataset, lookalikes, paths


def test_the_pairs_are_classes_of_their_network():
    runes = dataset.heads("runes")["shape"]
    letters = dataset.heads("tengwar")["letter"]
    assert ("certh_03", "certh_01") in lookalikes.mirror_pairs() and len(lookalikes.mirror_pairs()) >= 15
    assert all(a in runes and b in runes for a, b in lookalikes.pairs("runes"))
    assert all(a in letters and b in letters for a, b in lookalikes.pairs("tengwar"))


def test_mix_ups_are_counted_both_ways_within_each_pair_only():
    names = ["yanta", "hyarmen", "ore", "thule", "tinco"]
    truth = np.array([0, 0, 1, 1, 2, 3, 4])
    # Yanta read as hyarmen, hyarmen as yanta, ore as tinco and thule as ore.
    predicted = np.array([1, 0, 0, 1, 4, 2, 0])
    counts = lookalikes.mixed_up(truth, predicted, names, [("yanta", "hyarmen"), ("ore", "thule")])
    assert counts == {"yanta / hyarmen": 2, "ore / thule": 1}


def test_the_current_validation_pictures_come_first(tmp_path, monkeypatch):
    for stem in ("runes-validation-medium", "runes-validation", "runes-train", "tengwar-validation"):
        (tmp_path / f"{stem}.npz").write_bytes(b"")
    monkeypatch.setattr(paths, "PICTURES", tmp_path)
    assert list(lookalikes.validation_sets("runes")) == ["runes-validation", "runes-validation-medium"]
