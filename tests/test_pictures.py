"""The networks' pictures, for the demo's JavaScript to match.

tests/fixtures/pictures.json holds drawings, as strokes in board units, and the 48×48 picture
preprocess.picture makes of each, so that the demo's tests can check its own code against Python's without
running Python. The drawings are made from the stroke definitions, so the fonts aren't needed. Rewrite the
file with `uv run python tests/test_pictures.py`.
"""

import base64
import json
import math
from pathlib import Path

import numpy as np

from tengwar import generate, guides, preprocess, strokes, vary, warp

FIXTURE = Path(__file__).parent / "fixtures" / "pictures.json"


def definition(script, name):
    return strokes.load(script)[name][0]["strokes"]


def varied(script, name, seed):
    rng = generate.random("fixture", name, seed)
    on_lines = not generate.is_mark(script, name)
    drawn = vary.vary(
        definition(script, name), script, rng, on_lines=on_lines, curl=generate.CURLS.get(name, 0)
    )
    return warp.warp(drawn, script, rng, on_lines=on_lines)


def circle(cx, cy, radius, count):
    """A closed loop of many short segments, as the board records a stroke: a point every pixel or so."""
    return [
        [cx + radius * math.cos(2 * math.pi * i / count), cy + radius * math.sin(2 * math.pi * i / count)]
        for i in range(count + 1)
    ]


def moved(strokes_, scale=1.0, shift=0.0):
    """Strokes drawn `scale` times as tall, standing on the baseline, and raised by `shift`."""
    return [[[x * scale, y * scale + shift] for x, y in stroke] for stroke in strokes_]


def drawings():
    """(what, script, strokes): glyphs from both networks, plain and varied, and drawings that test edges."""
    tinco = definition("tengwar", "tinco")
    certh_01 = definition("runes", "certh_01")
    return [
        ("certh 1, as defined", "runes", certh_01),
        ("certh 1, 70% as tall, on the foot line", "runes", moved(certh_01, 0.7)),
        ("certh 1, raised by 0.1", "runes", moved(certh_01, shift=0.1)),
        ("certh 55a, a short stroke", "runes", definition("runes", "certh_55a")),
        ("certh 1, varied", "runes", varied("runes", "certh_01", 1)),
        ("rune k, varied", "runes", varied("runes", "rune_k", 2)),
        ("certh 39, a single stem", "runes", definition("runes", "certh_39")),
        ("certh 44, varied", "runes", varied("runes", "certh_44", 3)),
        ("tinco, varied", "tengwar", varied("tengwar", "tinco", 4)),
        ("silme, varied", "tengwar", varied("tengwar", "silme", 5)),
        ("extended anto, varied", "tengwar", varied("tengwar", "extended_anto", 6)),
        ("tinco with three dots above", "tengwar", tinco + definition("tengwar", "three_dots")),
        ("tinco, raised by 0.1", "tengwar", moved(tinco, shift=0.1)),
        ("a single dot", "tengwar", definition("tengwar", "dot")),
        ("a loop of 400 short segments", "tengwar", [circle(0.3, 0.5, 0.45, 400)]),
        (
            "a stem that runs off the top of the picture",
            "tengwar",
            [[[0, -0.5], [0, 2.3]], [[0, 1], [0.4, 1.4]]],
        ),
        (
            "two stems further apart than the picture is wide",
            "runes",
            [[[0, 0], [0, 1]], [[1.6, 0], [1.6, 1]]],
        ),
    ]


def rounded(strokes_):
    return [[[round(float(x), 4), round(float(y), 4)] for x, y in stroke] for stroke in strokes_]


def encode(picture):
    """A picture as base64 bytes, ink 0 to 255, row by row."""
    return base64.b64encode(np.round(picture * 255).astype(np.uint8).tobytes()).decode("ascii")


def decode(text):
    return np.frombuffer(base64.b64decode(text), dtype=np.uint8).reshape(guides.SIZE, -1) / 255


def make_fixture():
    rows = []
    for what, script, drawn in drawings():
        drawn = rounded(drawn)
        rows.append(
            {
                "what": what,
                "network": script,
                "strokes": drawn,
                "picture": encode(preprocess.picture(drawn, script)),
            }
        )
    return {
        "about": "Drawings in board units, and the 48×48 picture src/tengwar/preprocess.py makes of each, "
        "as base64 bytes, ink 0 to 255, row by row. Written by tests/test_pictures.py.",
        "drawings": rows,
    }


def test_the_fixture_holds_pythons_pictures_of_its_drawings():
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert [row["what"] for row in fixture["drawings"]] == [what for what, _, _ in drawings()]
    for row in fixture["drawings"]:
        fresh = preprocess.picture(row["strokes"], row["network"])
        assert np.abs(fresh - decode(row["picture"])).max() <= 0.5 / 255 + 1e-6, row["what"]


def test_the_fixture_covers_the_edges():
    rows = json.loads(FIXTURE.read_text(encoding="utf-8"))["drawings"]
    fixture = {row["what"]: (row["network"], decode(row["picture"])) for row in rows}
    # A dot is a round spot as wide as the pen.
    _, dot = fixture["a single dot"]
    assert 0.8 * math.pi * 1.25**2 < dot.sum() < 1.2 * math.pi * 1.25**2
    # Ink beyond the frame is cut off, so the stem reaches the picture's top row.
    _, tall = fixture["a stem that runs off the top of the picture"]
    assert tall[0].max() > 0.9
    # The picture is centred on the drawing, so two stems too far apart fall outside it.
    _, apart = fixture["two stems further apart than the picture is wide"]
    assert apart.max() == 0
    # A rune drawn short or high is fitted between the lines, so its picture is the one on the lines.
    _, on_lines = fixture["certh 1, as defined"]
    for what in ("certh 1, 70% as tall, on the foot line", "certh 1, raised by 0.1"):
        assert np.abs(fixture[what][1] - on_lines).mean() < 0.005, what
    # A Tengwar letter keeps its place on the lines.
    _, raised = fixture["tinco, raised by 0.1"]
    assert np.abs(raised - fixture["tinco with three dots above"][1]).sum() > 20


def test_a_rune_at_least_six_tenths_of_its_height_is_fitted_between_the_lines():
    short = [[[0.2, 0.1], [0.2, 0.8]], [[0.2, 0.8], [0.5, 0.6]]]
    fitted = preprocess.fitted(short, "runes")
    assert np.allclose(fitted[0], [[0.2 / 0.7, 0], [0.2 / 0.7, 1]])
    assert np.allclose(fitted[1], [[0.2 / 0.7, 1], [0.5 / 0.7, 0.5 / 0.7]])
    tall = [[[0, -0.1], [0, 1.1]]]
    assert np.allclose(preprocess.fitted(tall, "runes"), [[[0, 0], [0, 1]]])


def test_a_shorter_rune_and_a_tengwar_letter_stay_where_they_were_drawn():
    stroke = [[[0.3, 0.2], [0.5, 0.75]]]  # 0.55 of the rune's height, just under six tenths
    assert preprocess.fitted(stroke, "runes") == stroke
    letter = [[[0, 0.1], [0, 0.8]]]
    assert preprocess.fitted(letter, "tengwar") == letter


def test_an_empty_board_is_a_blank_picture():
    assert preprocess.picture([], "runes").max() == 0
    assert preprocess.picture([], "tengwar").shape == (guides.SIZE, guides.SIZE)


if __name__ == "__main__":
    FIXTURE.parent.mkdir(parents=True, exist_ok=True)
    fixture = make_fixture()
    # One drawing to a line, so that a diff shows which drawings changed.
    rows = ",\n".join("  " + json.dumps(row, ensure_ascii=False) for row in fixture["drawings"])
    text = (
        f'{{\n "about": {json.dumps(fixture["about"], ensure_ascii=False)},\n "drawings": [\n{rows}\n ]\n}}\n'
    )
    FIXTURE.write_text(text, encoding="utf-8", newline="\n")
    print(f"Wrote {FIXTURE}")
