"""Checks on the glyph generator: the guide lines, the stroke definitions, the tracer and the renderer.

None of these needs the fonts, which git ignores: the tracer is tried on shapes drawn here.
"""

import numpy as np
import pytest
from PIL import Image, ImageDraw

from tengwar import guides, reference, render, strokes, trace
from tengwar.fonts import FONTS

SCRIPTS = ("runes", "tengwar")


@pytest.fixture(scope="module", params=SCRIPTS)
def script(request):
    return request.param


@pytest.fixture(scope="module")
def definitions():
    return {script: strokes.load(script) for script in SCRIPTS}


def test_the_guide_lines_run_bottom_to_top_inside_the_frame(script):
    lines = guides.board_lines(script)
    bottom, top = guides.frame(script)
    assert lines == sorted(lines)
    assert bottom < lines[0] and lines[-1] < top
    assert 0 in lines
    assert len(lines) == {"runes": 2, "tengwar": 4}[script]


def test_every_class_has_a_stroke_definition(definitions):
    runes = [row["class"] for row in reference.runes()]
    tengwar = [row["class"] for row in reference.tengwar_letters() + reference.tengwar_marks()]
    assert sorted(definitions["runes"]) == sorted(runes)
    assert sorted(definitions["tengwar"]) == sorted(tengwar)


def test_stroke_definitions_come_only_from_fonts_whose_outlines_may_ship(definitions, script):
    for name, variants in definitions[script].items():
        for variant in variants:
            assert FONTS[variant["font"]].outlines, (name, variant["font"])


def test_strokes_lie_inside_the_frame(definitions, script):
    bottom, top = guides.frame(script)
    for name, variants in definitions[script].items():
        for variant in variants:
            assert variant["strokes"], name
            for stroke in variant["strokes"]:
                for _, y in stroke:
                    assert bottom <= y <= top, (name, y)


def test_each_doubled_mark_is_two_copies_of_its_single_mark(definitions):
    tengwar = definitions["tengwar"]
    for doubled, single in strokes.DOUBLED.items():
        pair = tengwar[doubled][0]["strokes"]
        one = tengwar[single][0]["strokes"]
        assert len(pair) == 2 * len(one)
        for a, b in zip(pair[: len(one)], pair[len(one) :], strict=True):
            shift = np.array(b) - np.array(a)
            assert np.allclose(shift[:, 1], 0, atol=0.002) and np.ptp(shift[:, 0]) < 0.002


def test_a_fonts_own_lines_map_onto_the_boards_lines():
    font_lines = guides.FontLines((-140.0, 0.0, 400.0, 760.0), "tengwar")
    _, y = font_lines.to_board(0, np.array(font_lines.lines))
    assert np.allclose(y, guides.board_lines("tengwar"))
    assert np.allclose(font_lines.to_font_y(y), font_lines.lines)
    assert font_lines.unit == 400


def test_a_drawing_keeps_its_height_on_the_lines():
    """A stem from the baseline to the top line fills the strip between the lines; half of it, half."""
    full = render.draw([[(0, 0), (0, 1)]], "runes", pen=2)
    half = render.draw([[(0, 0), (0, 0.5)]], "runes", pen=2)
    rows = lambda ink: np.flatnonzero(ink.max(axis=1) > 0.5)  # noqa: E731
    base, top = [round(r) for r in reversed(sorted(rows_of_lines("runes")))]
    assert abs(rows(full)[-1] - base) <= 1 and abs(rows(full)[0] - top) <= 1
    assert abs(rows(half)[-1] - base) <= 1 and abs(rows(half)[0] - (base + top) / 2) <= 1.5


def rows_of_lines(script):
    k = render.scale(script)
    top = guides.frame(script)[1]
    return [(top - y) * k for y in guides.board_lines(script)]


def test_a_picture_is_48_by_48_with_ink_between_0_and_1(definitions, script):
    name, variants = next(iter(definitions[script].items()))
    ink = render.draw(variants[0]["strokes"], script, pen=2.5)
    assert ink.shape == (guides.SIZE, guides.SIZE)
    assert ink.dtype == np.float32
    assert 0 <= ink.min() and ink.max() <= 1 and ink.max() > 0.9


def drawn(lines, width=20, size=400):
    """A mask of thick straight strokes, as a font would draw them."""
    image = Image.new("L", (size, size), 0)
    canvas = ImageDraw.Draw(image)
    for line in lines:
        canvas.line(line, fill=255, width=width)
    return np.asarray(image) > 127


def test_the_tracer_draws_a_stem_crossed_by_a_bar_as_two_strokes_reaching_the_ends_of_the_ink():
    mask = drawn([[(200, 40), (200, 360)], [(80, 200), (320, 200)]])
    traced = trace.trace(mask, width=20, tolerance=2, straight=True)
    assert len(traced) == 2
    ends = sorted(tuple(np.round(p, -1)) for stroke in traced for p in (stroke[0], stroke[-1]))
    assert ends == sorted([(200, 40), (200, 360), (80, 200), (320, 200)])


def test_the_tracer_runs_a_branch_on_to_the_stem_it_meets():
    mask = drawn([[(150, 40), (150, 360)], [(150, 200), (330, 330)]])
    traced = trace.trace(mask, width=20, tolerance=2, straight=True)
    assert len(traced) == 2
    branch = min(traced, key=lambda stroke: np.hypot(*np.subtract(stroke[0], stroke[-1])))
    joined = min(branch[0], branch[-1], key=lambda p: p[0])
    assert np.hypot(joined[0] - 150, joined[1] - 200) < 8


def test_the_tracer_puts_back_a_sharp_corner():
    mask = drawn([[(100, 60), (300, 200)], [(300, 200), (100, 340)]])
    traced = trace.trace(mask, width=20, tolerance=2, straight=True)
    assert len(traced) == 1 and len(traced[0]) == 3
    assert np.hypot(traced[0][1][0] - 300, traced[0][1][1] - 200) < 6


def test_the_tracer_makes_a_dot_a_single_point():
    image = Image.new("L", (200, 200), 0)
    ImageDraw.Draw(image).ellipse([90, 90, 112, 112], fill=255)
    traced = trace.trace(np.asarray(image) > 127, width=20)
    assert len(traced) == 1 and len(traced[0]) == 1
    assert np.allclose(traced[0][0], (101, 101), atol=1)


def test_the_tracer_closes_a_ring():
    image = Image.new("L", (300, 300), 0)
    ImageDraw.Draw(image).ellipse([50, 50, 250, 250], outline=255, width=20)
    traced = trace.trace(np.asarray(image) > 127, width=20, tolerance=1)
    assert len(traced) == 1
    assert np.allclose(traced[0][0], traced[0][-1])


def test_the_fit_check_tells_a_good_trace_from_a_missing_stroke():
    mask = drawn([[(200, 40), (200, 360)], [(80, 200), (320, 200)]])
    good = trace.trace(mask, width=20, tolerance=2, straight=True)
    coverage, on_ink = trace.fit(mask, good, 20)
    assert coverage > 0.97 and on_ink > 0.95
    coverage, _ = trace.fit(mask, good[:1], 20)
    assert coverage < 0.8


def test_the_tracer_draws_a_diamond_as_one_closed_stroke_with_four_corners():
    corners = [(200, 60), (320, 200), (200, 340), (80, 200)]
    image = Image.new("L", (400, 400), 0)
    ImageDraw.Draw(image).line(corners + corners[:2], fill=255, width=20, joint="curve")
    mask = np.asarray(image) > 127
    traced = trace.trace(mask, width=20, tolerance=2, straight=True)
    assert len(traced) == 1 and len(traced[0]) == 5
    assert np.allclose(traced[0][0], traced[0][-1])
    for point in traced[0][:-1]:
        assert min(np.hypot(point[0] - x, point[1] - y) for x, y in corners) < 8
