"""Checks on training (step 3): the training pictures, the network, its export as 16-bit integers, the NumPy
forward pass, and the scores.

The pictures here come from the stroke definitions alone, with the Tengwar marks at fixed places, since the
fonts aren't downloaded in CI. The checks on the network itself need PyTorch, which is in the optional
`model` group, and skip without it.
"""

import numpy as np
import pytest

from tengwar import dataset, export, forward, generate, marks, reference, render, strokes, train, warp

RUNES = dataset.heads("runes")["shape"]
TENGWAR = dataset.heads("tengwar")
POSITIONS = ["above", "bar_above", "hook_above", "bar_below", "below", "hook"]


@pytest.fixture
def definitions_only(monkeypatch):
    """The generator drawing from the stroke definitions alone, with no pen matching from the fonts, and
    placing Tengwar marks at the same places on every letter, rather than where the fonts place them."""

    def sources(script, name):
        return tuple(
            generate.Source(f"{v['font']} (definition)", generate.freeze(v["strokes"]), v["char"])
            for v in strokes.load(script)[name]
        )

    fixed = {"above": (0.5, 1.15), "below": (0.5, -0.1), "hook": (0.9, 0.1)}
    places = {
        (letter, slot): [marks.Place("fixed", across, height)]
        for letter in TENGWAR["letter"]
        for slot, (across, height) in fixed.items()
    }
    monkeypatch.setattr(generate, "sources", sources)
    monkeypatch.setattr(marks, "places", lambda: places)


def test_the_rune_network_has_one_output_for_each_shape():
    assert RUNES == [row["class"] for row in reference.runes()]
    assert len(RUNES) == 68
    for table in (reference.hobbit(), reference.erebor()):
        assert {row["class"] for row in table} <= set(RUNES)


def test_pictures_are_labelled_in_order_and_the_same_each_time(definitions_only):
    made = dataset.make("runes", "train", 3, workers=0, log=lambda _: None)
    assert made.images.shape == (3 * len(RUNES), 48, 48) and made.images.dtype == np.uint8
    assert (made.labels["shape"] == np.repeat(np.arange(len(RUNES)), 3)).all()
    assert (made.images.reshape(len(made), -1).max(axis=1) > 200).all()  # every picture has ink
    assert made.font_names == ["Alco Sans", "Constructium", "Noto Sans Runic"]
    again = dataset.make("runes", "train", 3, workers=0, log=lambda _: None)
    assert (again.images == made.images).all()
    other = dataset.make("runes", "validation", 3, workers=0, log=lambda _: None)
    assert (other.images != made.images).any(axis=(1, 2)).all()  # new drawings, every one


def test_more_pictures_keep_the_first_ones(definitions_only, monkeypatch):
    monkeypatch.setattr(dataset, "CHUNK", 2)
    two = dataset.make("runes", "train", 2, workers=0, log=lambda _: None)
    three = dataset.make("runes", "train", 3, workers=0, log=lambda _: None)
    first_two = np.arange(len(three)) % 3 < 2
    assert (three.images[first_two] == two.images).all()


def test_the_tengwar_network_has_a_letter_head_and_one_head_for_each_mark_position():
    assert list(TENGWAR) == ["letter", *POSITIONS]
    assert TENGWAR["letter"] == [row["class"] for row in reference.tengwar_letters()]
    assert len(TENGWAR["letter"]) == 45
    for row in reference.tengwar_marks():
        assert row["class"] in TENGWAR[row["position"]]
    sizes = {position: len(TENGWAR[position]) for position in POSITIONS}
    assert sizes == {"above": 11, "bar_above": 2, "hook_above": 2, "bar_below": 2, "below": 3, "hook": 2}
    assert all(TENGWAR[position][0] == dataset.NONE for position in POSITIONS)


def test_tengwar_pictures_are_labelled_with_their_letter_and_marks(definitions_only):
    made = dataset.make("tengwar", "train", 4, workers=0, log=lambda _: None)
    letters = TENGWAR["letter"]
    assert made.images.shape == (4 * len(letters), 48, 48)
    assert (made.labels["letter"] == np.repeat(np.arange(len(letters)), 4)).all()
    assert (made.images.reshape(len(made), -1).max(axis=1) > 200).all()
    assert made.font_names == ["Constructium"]
    labels = {position: made.labels[position] for position in POSITIONS}
    # Every mark turns up, and the rules of random_marks hold.
    for position in POSITIONS:
        assert set(labels[position]) == set(range(len(TENGWAR[position]))), position
    assert not ((labels["bar_above"] > 0) & (labels["hook_above"] > 0)).any()
    assert not ((labels["hook"] > 0) & ((labels["below"] > 0) | (labels["bar_below"] > 0))).any()
    carries = np.isin(np.array(letters)[made.labels["letter"]], list(marks.HOOK_LETTERS))
    assert not (labels["hook"][~carries] > 0).any()
    again = dataset.make("tengwar", "train", 4, workers=0, log=lambda _: None)
    assert (again.images == made.images).all()
    assert all((again.labels[head] == made.labels[head]).all() for head in TENGWAR)


def test_a_mark_left_out_of_the_picture_is_labelled_none(definitions_only, monkeypatch):
    sample_marked = generate.sample_marked
    kept = []

    def no_room_above(letter, marks_, rng, amount=generate.AMOUNT, **options):
        picture, used = sample_marked(letter, marks_, rng, amount, **options)
        used.pop("above", None)
        kept.append("bar_below" in used)  # there may be no room below a long letter, such as esse
        return picture, used

    monkeypatch.setattr(generate, "random_marks", lambda *_: {"above": "dot", "bar_below": "bar_below"})
    monkeypatch.setattr(generate, "sample_marked", no_room_above)
    made = dataset.make("tengwar", "train", 1, workers=0, log=lambda _: None)
    assert (made.labels["above"] == 0).all()
    assert list(made.labels["bar_below"] == 1) == kept and sum(kept) > 40
    assert (made.labels["hook"] == 0).all()


def test_tengwar_pictures_are_moved_off_the_lines_and_rune_pictures_are_not(definitions_only, monkeypatch):
    moved = []
    off_lines = warp.off_lines

    def counted(strokes_, script, rng):
        moved.append(script)
        return off_lines(strokes_, script, rng)

    monkeypatch.setattr(warp, "off_lines", counted)
    dataset.make("tengwar", "train", 1, workers=0, log=lambda _: None)
    assert moved == ["tengwar"] * len(TENGWAR["letter"])
    moved.clear()
    dataset.make("runes", "train", 1, workers=0, log=lambda _: None)
    assert moved == []


def test_about_one_tengwar_picture_in_five_is_a_bare_letter():
    rng = np.random.default_rng(4)
    chosen = [generate.random_marks(letter, rng, dataset.MARK_MIX) for letter in TENGWAR["letter"] * 200]
    assert 0.18 < np.mean([not c for c in chosen]) < 0.25
    assert 0.47 < np.mean(["above" in c for c in chosen]) < 0.53


def test_kept_pictures_are_made_again_when_their_settings_change():
    key = dataset.fingerprint("runes", "train", 2000)
    assert key == dataset.fingerprint("runes", "train", 2000)
    assert key != dataset.fingerprint("runes", "train", 1000)
    assert key != dataset.fingerprint("runes", "validation", 2000)


def test_16_bit_weights_are_within_half_a_step():
    rng = np.random.default_rng(0)
    values = rng.normal(0, 0.3, size=(64, 1600))
    encoded = export.encode(values)
    decoded = export.decode(encoded)
    assert decoded.shape == values.shape
    assert np.abs(decoded - values).max() <= encoded["scale"] / 2 + 1e-12
    assert np.abs(decoded).max() == pytest.approx(np.abs(values).max())
    assert (export.decode(export.encode(np.zeros(3))) == 0).all()


def test_the_numpy_convolution_and_pooling_are_the_textbook_ones():
    rng = np.random.default_rng(1)
    x, weight, bias = rng.normal(size=(2, 3, 7, 6)), rng.normal(size=(4, 3, 3, 3)), rng.normal(size=4)
    expected = np.zeros((2, 4, 5, 4))
    for n in range(2):
        for f in range(4):
            for r in range(5):
                for c in range(4):
                    expected[n, f, r, c] = (x[n, :, r : r + 3, c : c + 3] * weight[f]).sum() + bias[f]
    assert np.allclose(forward.convolve(x, weight, bias), expected)
    pooled = forward.pool(x)
    assert pooled.shape == (2, 3, 3, 3)  # the odd last row is dropped
    assert pooled[1, 2, 1, 2] == x[1, 2, 2:4, 4:6].max()


def test_masking_allows_only_the_selected_systems_shapes():
    logits = np.array([[5.0, 1.0, 2.0], [0.0, 3.0, 4.0]])
    assert list(train.masked(logits, [1, 2])) == [2, 2]
    assert list(train.masked(logits, [0, 1])) == [0, 1]


def test_scores_count_mistakes_and_score_each_rune_system():
    names = RUNES
    hobbit = [names.index(row["class"]) for row in reference.hobbit()]
    only_hobbit = sorted(set(hobbit) - {names.index(row["class"]) for row in reference.erebor()})
    not_hobbit = next(i for i in range(len(names)) if i not in hobbit)
    truth = np.array([hobbit[0], hobbit[0], only_hobbit[0], not_hobbit])
    logits = np.full((4, len(names)), -5.0)
    logits[0, hobbit[0]] = 5  # right
    logits[1, hobbit[1]] = 5  # wrong
    logits[2, not_hobbit] = 5  # wrong overall, but right among the Hobbit runes
    logits[2, only_hobbit[0]] = 4
    logits[3, not_hobbit] = 5  # right
    pictures = dataset.Pictures(
        np.zeros((4, 48, 48), np.uint8), {"shape": truth}, np.array([0, 0, 1, 1]), ["A", "B"]
    )
    result = train.scores("runes", {"shape": names}, {"shape": logits}, pictures)
    assert result["shape"]["accuracy"] == 0.5
    assert result["shape"]["by_font"] == {"A": 0.5, "B": 0.5}
    assert (names[hobbit[0]], names[hobbit[1]], 1) in result["shape"]["confusions"]
    assert result["hobbit"]["pictures"] == 3
    assert result["hobbit"]["accuracy"] == pytest.approx(2 / 3)


def test_tengwar_scores_count_whole_glyphs_and_bare_and_marked_letters():
    heads = {"letter": ["a", "b"], "above": ["none", "dot"]}
    truth = {"letter": np.array([0, 0, 1, 1]), "above": np.array([0, 1, 0, 1])}
    logits = {
        "letter": np.array([[1.0, 0], [1, 0], [0, 1], [1, 0]]),  # the last letter is wrong
        "above": np.array([[1.0, 0], [1, 0], [1, 0], [0, 1]]),  # the second mark is wrong
    }
    pictures = dataset.Pictures(np.zeros((4, 48, 48), np.uint8), truth, np.zeros(4, np.int8), ["A"])
    result = train.scores("tengwar", heads, logits, pictures)
    assert result["whole"]["accuracy"] == 0.5
    assert result["letter"]["accuracy"] == 0.75
    assert result["letter"]["bare"] == 1.0 and result["letter"]["marked"] == 0.5
    assert result["above"]["accuracy"] == 0.75


def test_holding_out_a_font_leaves_its_pictures_out_of_training_and_scores_them():
    def pictures(labels, fonts):
        n = len(labels)
        return dataset.Pictures(
            np.arange(n, dtype=np.uint8)[:, None, None] * np.ones((1, 48, 48), np.uint8),
            {"shape": np.array(labels, np.int16)},
            np.array(fonts, np.int8),
            ["A", "B"],
        )

    training = pictures([0, 0, 1, 1, 2], [0, 1, 0, 1, 1])  # only B draws class 2
    validation = pictures([0, 1, 2, 0, 1, 2], [0, 0, 1, 1, 1, 1])
    rest, stop_on, held = train.held_out(training, validation, "B", "shape")
    assert list(rest.labels["shape"]) == [0, 1] and (rest.fonts == 0).all()
    assert list(stop_on.labels["shape"]) == [0, 1] and (stop_on.fonts == 0).all()
    assert list(held.labels["shape"]) == [0, 1]  # class 2 has no training pictures left, so isn't scored
    assert list(held.images[:, 0, 0]) == [3, 4]
    with pytest.raises(SystemExit):
        train.held_out(training, validation, "C", "shape")


# The network itself, which needs PyTorch.


def line_pictures(count, rng):
    """Pictures of three made-up classes: a stem, a bar and a slash, drawn with the pen at random places."""
    images, labels = [], []
    for i in range(count):
        label = i % 3
        x, y, length = rng.uniform(0.2, 0.6), rng.uniform(0.0, 0.3), rng.uniform(0.5, 0.8)
        stroke = [
            [(x, y), (x, y + length)],
            [(x - length / 2, y + 0.4), (x + length / 2, y + 0.4)],
            [(x, y), (x + length * 0.7, y + length * 0.7)],
        ][label]
        images.append(np.round(render.draw([stroke], "runes", 2.5) * 255).astype(np.uint8))
        labels.append(label)
    return dataset.Pictures(
        np.stack(images), {"shape": np.array(labels, np.int16)}, np.zeros(count, np.int8), ["hand"]
    )


def test_the_network_has_the_planned_maps_and_size():
    torch = pytest.importorskip("torch")
    from tengwar import network

    net = network.Network({"shape": 68})
    first, second = net.maps(torch.zeros(2, 1, 48, 48))
    assert first.shape == (2, 8, 46, 46) and second.shape == (2, 16, 21, 21)
    assert net(torch.zeros(2, 48, 48))["shape"].shape == (2, 68)
    assert sum(v.size for v in network.weights(net).values()) == 108_132
    tengwar = network.Network({head: len(names) for head, names in TENGWAR.items()})
    assert sum(v.size for v in network.weights(tengwar).values()) == 108_067


def test_the_numpy_forward_pass_matches_pytorch():
    torch = pytest.importorskip("torch")
    from tengwar import network

    torch.manual_seed(0)
    net = network.Network({"shape": 68, "other": 3})
    pictures = line_pictures(6, np.random.default_rng(2))
    expected = network.logits(net, pictures.images)
    (first, second), ours = forward.run(network.weights(net), pictures.images / 255)
    with torch.no_grad():
        maps = net.maps(torch.from_numpy(pictures.images).float()[:, None] / 255)
    assert np.allclose(first, maps[0].numpy(), atol=1e-5) and np.allclose(second, maps[1].numpy(), atol=1e-5)
    for head in ("shape", "other"):
        assert np.allclose(ours[head], expected[head], atol=1e-4)
    # And from the 16-bit weights, as the demo will run it, nearly the same.
    exported = export.exported("runes", {"shape": RUNES, "other": ["a", "b", "c"]}, network.weights(net))
    quantised = forward.logits(export.layers(exported), pictures.images / 255)
    assert np.abs(quantised["shape"] - expected["shape"]).max() < 1e-3


def test_the_network_learns_made_up_shapes(monkeypatch):
    pytest.importorskip("torch")
    from tengwar import network

    monkeypatch.setattr(network, "EPOCHS", 4)
    monkeypatch.setattr(network, "BATCH", 32)
    rng = np.random.default_rng(3)
    training, validation = line_pictures(600, rng), line_pictures(90, rng)
    trained, history = network.train(
        training, validation, {"shape": ["stem", "bar", "slash"]}, log=lambda _: None
    )
    assert history[-1]["accuracy"]["shape"] > 0.95
    assert (
        train.accuracy_of(
            validation.labels["shape"], network.logits(trained, validation.images)["shape"].argmax(1)
        )
        > 0.95
    )
