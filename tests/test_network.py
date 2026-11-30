"""Checks on training (step 3): the training pictures, the network, its export as 16-bit integers, the NumPy
forward pass, and the scores.

The pictures here come from the stroke definitions alone, since the fonts aren't downloaded in CI. The
checks on the network itself need PyTorch, which is in the optional `model` group, and skip without it.
"""

import numpy as np
import pytest

from tengwar import dataset, export, forward, generate, reference, render, strokes, train

RUNES = dataset.heads("runes")["shape"]


@pytest.fixture
def definitions_only(monkeypatch):
    """The generator drawing from the stroke definitions alone, with no pen matching from the fonts."""

    def sources(script, name):
        return tuple(
            generate.Source(f"{v['font']} (definition)", generate.freeze(v["strokes"]), v["char"])
            for v in strokes.load(script)[name]
        )

    monkeypatch.setattr(generate, "sources", sources)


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
