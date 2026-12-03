"""The networks the demo runs, and PyTorch's answers with them, for the demo's JavaScript to match.

demo/public/model/ holds the exported networks the demo runs (`uv run python -m tengwar.export` copies them
from data/model/). tests/fixtures/forward.json holds what PyTorch makes of the pictures in
tests/fixtures/pictures.json with those networks, their 16-bit weights loaded into it: each head's logits,
and for one picture of each network, both layers' feature maps. It also holds PyTorch's answer on each
head for each of Mark's test drawings (drawings/test/), from preprocess.py's pictures of them. The demo's
tests check its forward pass (demo/src/network.js) against it, and that from its own pictures of Mark's
drawings it gives the same answers, without running Python.

The fixture records each network file's SHA-256, so it must be written again whenever the demo's networks
change: `uv sync --group model`, then `uv run python tests/test_forward.py`.
"""

import base64
import hashlib
import json
from pathlib import Path

import numpy as np
import pytest

from tengwar import dataset, export, forward, paths, preprocess

FIXTURES = Path(__file__).parent / "fixtures"
FIXTURE = FIXTURES / "forward.json"
PICTURES = FIXTURES / "pictures.json"
SCRIPTS = ("runes", "tengwar")
WITH_MAPS = {"runes": "certh 1, varied", "tengwar": "tinco with three dots above"}


def sha256(script):
    return hashlib.sha256(export.demo_path(script).read_bytes()).hexdigest()


def demo_network(script):
    return json.loads(export.demo_path(script).read_text(encoding="utf-8"))


def pictures():
    """(what, network, picture) for each drawing in the pictures fixture, ink 0 to 1 in steps of 1/255."""
    rows = json.loads(PICTURES.read_text(encoding="utf-8"))["drawings"]
    return [
        (
            row["what"],
            row["network"],
            np.frombuffer(base64.b64decode(row["picture"]), dtype=np.uint8).reshape(48, 48) / 255,
        )
        for row in rows
    ]


def drawings(script):
    lines = (paths.DRAWINGS / "test" / f"{script}.jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def drawn_pictures(script):
    return np.stack([preprocess.picture(row["strokes"], script) for row in drawings(script)])


def floats(values):
    """Values as base64 32-bit floats, little-endian, in order."""
    return base64.b64encode(np.asarray(values, dtype="<f4").tobytes()).decode("ascii")


def unfloats(text):
    return np.frombuffer(base64.b64decode(text), dtype="<f4")


def make_fixture():
    """What PyTorch makes of the pictures with the demo's networks."""
    import torch

    from tengwar import network

    nets = {}
    for script in SCRIPTS:
        exported = demo_network(script)
        net = network.Network({head: len(names) for head, names in exported["heads"].items()})
        net.load_state_dict(
            {
                name: torch.tensor(values, dtype=torch.float32)
                for name, values in export.layers(exported).items()
            }
        )
        nets[script] = net.eval()
    rows, maps = [], {}
    with torch.no_grad():
        for what, script, picture in pictures():
            x = torch.tensor(picture, dtype=torch.float32)[None]
            logits = nets[script](x)
            rows.append(
                {
                    "what": what,
                    "network": script,
                    "logits": {
                        head: [round(float(v), 6) for v in values[0]] for head, values in logits.items()
                    },
                }
            )
            if WITH_MAPS[script] == what:
                first, second = nets[script].maps(x[:, None])
                maps[script] = {
                    "what": what,
                    "first": floats(first[0].flatten()),
                    "second": floats(second[0].flatten()),
                }
        answers = {}
        for script in SCRIPTS:
            logits = nets[script](torch.tensor(drawn_pictures(script), dtype=torch.float32))
            answers[script] = {head: values.argmax(1).tolist() for head, values in logits.items()}
    return {
        "about": "What PyTorch makes of tests/fixtures/pictures.json's pictures with the networks in "
        "demo/public/model/: each head's logits, and for one picture of each network, the feature maps "
        "of both layers after ReLU, as base64 32-bit floats, map after map, row by row; and the class it "
        "reads on each head for each of Mark's test drawings, in drawings/test/'s order. "
        "Written by tests/test_forward.py.",
        "sha256": {script: sha256(script) for script in SCRIPTS},
        "pictures": rows,
        "maps": maps,
        "drawings": answers,
    }


def fixture():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def test_the_fixture_is_of_the_demos_networks():
    assert fixture()["sha256"] == {script: sha256(script) for script in SCRIPTS}, (
        "the demo's networks changed: write the fixture again with `uv run python tests/test_forward.py`"
    )


def test_the_demos_networks_have_the_class_lists_heads_and_fit_the_budget():
    for script in SCRIPTS:
        assert demo_network(script)["heads"] == dataset.heads(script), script
    assert sum(export.demo_path(script).stat().st_size for script in SCRIPTS) <= export.BUDGET
    assert export.demo_path("runes").parent == paths.ROOT / "demo" / "public" / "model"


def test_the_numpy_forward_pass_gives_pytorchs_answers_with_the_demos_networks():
    expected = fixture()
    assert [row["what"] for row in expected["pictures"]] == [what for what, _, _ in pictures()]
    for script in SCRIPTS:
        layers = export.layers(demo_network(script))
        mine = [
            (row, picture)
            for row, (_, _, picture) in zip(expected["pictures"], pictures(), strict=True)
            if row["network"] == script
        ]
        (first, second), logits = forward.run(layers, np.stack([picture for _, picture in mine]))
        for i, (row, _) in enumerate(mine):
            assert set(row["logits"]) == set(logits)
            for head, values in row["logits"].items():
                assert np.abs(logits[head][i] - values).max() < 1e-4, (row["what"], head)
            if expected["maps"][script]["what"] == row["what"]:
                assert np.abs(first[i].flatten() - unfloats(expected["maps"][script]["first"])).max() < 1e-4
                assert np.abs(second[i].flatten() - unfloats(expected["maps"][script]["second"])).max() < 1e-4
    assert set(expected["maps"]) == set(SCRIPTS)


def test_the_numpy_forward_pass_reads_marks_drawings_as_pytorch_does():
    expected = fixture()["drawings"]
    for script in SCRIPTS:
        logits = forward.logits(export.layers(demo_network(script)), drawn_pictures(script))
        for head, answers in expected[script].items():
            assert len(answers) == len(drawings(script))
            # 32-bit and 64-bit arithmetic could split a near tie differently, though none does now.
            assert np.mean(logits[head].argmax(1) != answers) <= 0.01, (script, head)


def test_the_fixture_is_what_pytorch_makes_of_the_pictures():
    pytest.importorskip("torch")
    fresh, stored = make_fixture(), fixture()
    assert fresh["sha256"] == stored["sha256"]
    for a, b in zip(fresh["pictures"], stored["pictures"], strict=True):
        assert a["what"] == b["what"]
        for head in a["logits"]:
            assert np.abs(np.subtract(a["logits"][head], b["logits"][head])).max() < 1e-5, (a["what"], head)
    for script in SCRIPTS:
        for layer in ("first", "second"):
            gap = np.abs(
                unfloats(fresh["maps"][script][layer]) - unfloats(stored["maps"][script][layer])
            ).max()
            assert gap < 1e-5, (script, layer)
    assert fresh["drawings"] == stored["drawings"]


if __name__ == "__main__":
    made = make_fixture()
    # One picture to a line, so that a diff shows which answers changed.
    rows = ",\n".join("  " + json.dumps(row) for row in made["pictures"])
    maps = ",\n".join(
        f"  {json.dumps(script)}: {json.dumps(value)}" for script, value in made["maps"].items()
    )
    answers = ",\n".join(
        f"  {json.dumps(script)}: {json.dumps(value)}" for script, value in made["drawings"].items()
    )
    FIXTURE.write_text(
        f'{{\n "about": {json.dumps(made["about"])},\n "sha256": {json.dumps(made["sha256"])},\n'
        f' "pictures": [\n{rows}\n ],\n "maps": {{\n{maps}\n }},\n "drawings": {{\n{answers}\n }}\n}}\n',
        encoding="utf-8",
        newline="\n",
    )
    print(f"Wrote {FIXTURE}: {FIXTURE.stat().st_size:,} bytes")
