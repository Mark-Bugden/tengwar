"""Checks on the warps (warp.py): they never mirror, the slant and width keep every height, the pen keeps
its width, and the wobble moves lines by a fraction of a pixel.

Like test_generator.py, these need no fonts.
"""

import itertools

import numpy as np

from tengwar import generate, guides, render, warp

PEN = guides.GUIDES["pen"]


def test_no_warp_mirrors_a_drawing():
    """Each warp's matrix has a positive determinant, even at the high amount's furthest settings."""
    high = 1.5
    for slant, width, turn, height in itertools.product(
        [high * warp.SLANT[0], 0, high * warp.SLANT[1]],
        [1 - high * warp.WIDTH, 1 + high * warp.WIDTH],
        [-high * warp.MARK_TURN, 0, high * warp.MARK_TURN],
        [1 - high * warp.MARK_HEIGHT, 1 + high * warp.MARK_HEIGHT],
    ):
        assert np.linalg.det(warp.linear(slant, width, turn, height)) > 0


def test_the_slant_and_width_keep_every_height():
    points = np.array([[0.0, -0.75], [0.3, 0.0], [0.9, 1.0], [0.2, 1.75]])
    moved = points @ warp.linear(slant=15, width=1.1, turn=0).T
    assert np.allclose(moved[:, 1], points[:, 1])
    assert moved[3, 0] - moved[1, 0] > (points[3, 0] - points[1, 0]) * 1.1  # the top leans forwards


def test_the_same_seed_gives_the_same_warp():
    strokes = [[(0.2, 0.0), (0.2, 1.0)], [(0.2, 0.5), (0.7, 0.0)]]
    one = warp.warp(strokes, "runes", generate.random("warp", 1))
    assert one == warp.warp(strokes, "runes", generate.random("warp", 1))
    assert one != warp.warp(strokes, "runes", generate.random("warp", 2))


def test_the_wobble_moves_lines_by_a_fraction_of_a_pixel():
    px = render.scale("runes")
    line = np.array([[0.1, 0.0], [0.1, 1.0], [0.9, 1.0]])
    dense = warp.densified(line, warp.STEP / px)
    moved = warp.wobbled(
        [line], "runes", generate.random("wobble"), warp.WOBBLE / px, warp.WOBBLE_REACH / px, warp.STEP / px
    )
    shift = (moved[0] - dense) * px
    assert 0.5 * warp.WOBBLE < shift.std() < 1.5 * warp.WOBBLE
    assert np.abs(shift).max() < 4 * warp.WOBBLE


def test_a_line_is_cut_into_short_pieces_keeping_its_corners():
    line = np.array([[0.0, 0.0], [0.0, 1.0], [0.5, 1.0]])
    dense = warp.densified(line, 0.1)
    assert all(any(np.allclose(p, q) for q in dense) for p in line)
    assert np.linalg.norm(np.diff(dense, axis=0), axis=1).max() <= 0.1 + 1e-9


def test_the_pen_keeps_its_width():
    """A warped line is drawn with the same pen: its ink, over its length, is the pen's width."""
    px = render.scale("runes")
    for seed in range(5):
        strokes = warp.warp([[(0.5, 0.05), (0.5, 0.95)]], "runes", generate.random("pen", seed), amount=1.5)
        ink = render.draw(strokes, "runes", PEN).sum()
        length = sum(np.linalg.norm(np.diff(np.array(s), axis=0), axis=1).sum() for s in strokes) * px
        width = (ink - np.pi * (PEN / 2) ** 2) / length  # less the round ends
        assert abs(width - PEN) < 0.15 * PEN, seed


def test_off_lines_keeps_the_shape_standing_on_the_baseline_within_its_range():
    stem_and_arm = [[(0.0, 0.0), (0.0, 1.0)], [(0.0, 1.0), (0.5, 0.5)]]
    scales, shifts = [], []
    for seed in range(300):
        moved = np.array(warp.off_lines(stem_and_arm, "tengwar", generate.random("off lines", seed))).reshape(
            -1, 2
        )
        scale, shift = moved[1, 1] - moved[0, 1], moved[0, 1]
        assert np.allclose(
            moved[3], [0.5 * scale, 0.5 * scale + shift]
        )  # the same scale across: the same shape
        assert abs(scale - 1) <= warp.OFF_HEIGHT and abs(shift) <= warp.OFF_SHIFT
        scales.append(scale)
        shifts.append(shift)
    # Evenly across the range: the ends are as common as the middle.
    assert np.mean(np.abs(np.array(scales) - 1) > warp.OFF_HEIGHT / 2) > 0.4
    assert np.mean(np.abs(shifts) > warp.OFF_SHIFT / 2) > 0.4
    assert warp.off_lines(stem_and_arm, "tengwar", generate.random("off lines", 1)) == warp.off_lines(
        stem_and_arm, "tengwar", generate.random("off lines", 1)
    )


def test_off_lines_never_moves_a_drawing_out_of_the_frame():
    bottom, top = guides.frame("tengwar")
    extended = [[(0.0, -0.75), (0.0, 1.75)]]  # a stem from the descender line to the ascender line
    for seed in range(300):
        ys = [
            y
            for stroke in warp.off_lines(extended, "tengwar", generate.random("tall", seed))
            for _, y in stroke
        ]
        assert bottom <= min(ys) and max(ys) <= top
    # Too tall to fit even at its smallest, 0.85 as tall: it is left as it was.
    too_tall = [[(0.0, -1.5), (0.0, 2.0)]]
    assert warp.off_lines(too_tall, "tengwar", generate.random("too tall", 0)) == too_tall
