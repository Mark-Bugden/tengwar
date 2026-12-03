"""Checks on stroke variation (vary.py): the same seed gives the same drawing, the drawing stays in the frame
and on the guide lines, joins get gaps and overshoots, and nothing is mirrored. The checks on the frame and
the lines are made on the finished drawing, varied and then warped (warp.py); test_warp.py checks the warps.

Like test_generator.py, these need no fonts: they vary the committed stroke definitions.
"""

import numpy as np
import pytest
from scipy import ndimage

from tengwar import generate, guides, lookalikes, render, strokes, vary

SCRIPTS = ("runes", "tengwar")
SEEDS = range(12)


@pytest.fixture(scope="module")
def definitions():
    return {script: strokes.load(script) for script in SCRIPTS}


def source(variant):
    return generate.Source(variant["font"], generate.freeze(variant["strokes"]))


def varied(script, name, variant, seed, amount=generate.AMOUNT):
    """The finished drawing: varied, then warped."""
    return generate.varied(source(variant), script, name, generate.random("test", name, seed), amount)


def stroke_varied(script, name, variant, seed, amount=generate.AMOUNT):
    """The drawing varied, but not warped."""
    rng = generate.random("test", name, seed)
    on_lines = not generate.is_mark(script, name)
    return vary.vary(variant["strokes"], script, rng, amount, on_lines, curl=generate.CURLS.get(name, 0))


def extent(drawn):
    points = np.array([p for stroke in drawn for p in stroke])
    return points.min(axis=0), points.max(axis=0)


def test_the_same_seed_gives_the_same_drawing_and_another_seed_a_different_one(definitions):
    for script, name in [("runes", "certh_37"), ("tengwar", "ando"), ("tengwar", "right_curl")]:
        variant = definitions[script][name][0]
        assert varied(script, name, variant, 1) == varied(script, name, variant, 1)
        assert varied(script, name, variant, 1) != varied(script, name, variant, 2)


def test_with_no_variation_a_drawing_is_its_source(definitions):
    for script in SCRIPTS:
        for name, variants in definitions[script].items():
            if name in generate.CURLS:
                continue
            for variant in variants:
                drawn = render.draw(varied(script, name, variant, 0, amount=0), script, pen=2.5)
                assert np.allclose(drawn, source(variant).draw(script, 2.5), atol=0.02), name


@pytest.mark.parametrize("script", SCRIPTS)
def test_varied_drawings_stay_inside_the_frame(definitions, script):
    bottom, top = guides.frame(script)
    for name, variants in definitions[script].items():
        for variant in variants:
            for seed in SEEDS:
                low, high = extent(varied(script, name, variant, seed, vary.AMOUNTS["high"]))
                assert bottom <= low[1] and high[1] <= top, (name, seed)
                own_low, own_high = extent(variant["strokes"])
                room = max(
                    top - bottom - guides.GUIDES["pen"] / render.scale(script), own_high[0] - own_low[0]
                )
                assert high[0] - low[0] <= room + 1e-9, (name, seed)  # fits across the picture


@pytest.mark.parametrize("script", SCRIPTS)
def test_varied_drawings_keep_their_height_on_the_lines(definitions, script):
    """No glyph rises above or sinks below where its source reaches by more than a little, at the amount
    the training pictures use. A gap at a join may still leave it a little shorter."""
    for name, variants in definitions[script].items():
        if generate.is_mark(script, name):
            continue
        for variant in variants:
            own_low, own_high = extent(variant["strokes"])
            for seed in SEEDS:
                low, high = extent(varied(script, name, variant, seed))
                assert high[1] - own_high[1] < 0.25 and own_low[1] - low[1] < 0.25, (name, seed)


# Letters that differ only in how far a stem reaches, and which end: the second of each pair reaches further.
HEIGHT_PAIRS = [
    ("short_carrier", "long_carrier", "foot"),
    ("yanta", "hyarmen", "top"),
    ("ore", "thule", "top"),
    ("vala", "formen", "top"),
    # Each extended letter's stem reaches further up than the letter with its stem down, and further down
    # than the letter with its stem up.
    *(
        pair
        for down, up, extended in [
            ("tinco", "thule", "extended_tinco"),
            ("parma", "formen", "extended_parma"),
            ("quesse", "hwesta", "extended_quesse"),
            ("ando", "anto", "extended_anto"),
            ("umbar", "ampa", "extended_ampa"),
            ("ungwe", "unque", "extended_ungwe"),
        ]
        for pair in [(down, extended, "top"), (up, extended, "foot")]
    ),
]


@pytest.mark.parametrize(("short", "tall", "end"), HEIGHT_PAIRS)
def test_height_pairs_never_drift_into_each_other(definitions, short, tall, end):
    def reaches(name):
        result = []
        for variant in definitions["tengwar"][name]:
            for seed in range(30):
                low, high = extent(varied("tengwar", name, variant, seed))
                result.append(high[1] if end == "top" else -low[1])
        return np.array(result)

    assert reaches(short).max() + 0.4 < reaches(tall).min()


def test_joins_are_found_wherever_lines_meet_and_nowhere_else():
    tolerance = 0.03
    # A branch ending on a stem.
    pieces = [np.array([[0, 0], [0, 1]]), np.array([[0.4, 0.2], [0, 0.6]])]
    joins, touched = vary.find_joins(pieces, tolerance)
    assert joins == [(1, 1)] and touched == {0}
    # A corner within one stroke: split there, and both lines meet.
    pieces = vary.split_at_corners(np.array([[0, 1], [0, 0], [0.6, 0]]), leg=0.1)
    assert len(pieces) == 2
    assert vary.find_joins(pieces, tolerance)[0] == [(0, 1), (1, 0)]
    # A curve made of short lines isn't split.
    angles = np.linspace(0, np.pi, 20)
    assert len(vary.split_at_corners(np.column_stack([np.cos(angles), np.sin(angles)]) * 0.5, leg=0.1)) == 1
    # Two lines crossing: no ends meet anything.
    pieces = [np.array([[0, 0], [1, 1]]), np.array([[0, 1], [1, 0]])]
    assert vary.find_joins(pieces, tolerance)[0] == []
    # A closed ring meets itself.
    ring = np.column_stack([np.cos(np.linspace(0, 2 * np.pi, 30)), np.sin(np.linspace(0, 2 * np.pi, 30))])
    assert vary.find_joins([ring * 0.3], tolerance)[0] == [(0, 0), (0, 1)]


def test_a_line_ending_on_another_sometimes_stops_short_and_sometimes_runs_on():
    """A branch from the right meeting a stem: where its end lands, in pixels right of the stem's centre."""
    px = render.scale("runes")
    ends = []
    for seed in range(60):
        rng = generate.random("join", seed)
        drawn = vary.vary([[(0.3, 0), (0.3, 1)], [(0.8, 0.2), (0.3, 0.6)]], "runes", rng)
        stem, branch = np.array(drawn[0]), np.array(drawn[1])
        end = branch[-1]
        ends.append((end[0] - np.interp(end[1], stem[:, 1], stem[:, 0])) * px)
    ends = np.array(ends)
    pen = guides.GUIDES["pen"]
    assert (ends > pen).sum() >= 5  # a gap you can see
    assert (ends < -pen / 2).sum() >= 5  # an overshoot past the stem
    assert (np.abs(ends) < pen / 2).sum() >= 10  # meeting
    assert ends.max() < 4.5 * 1.1 + 1 and ends.min() > -3.0 * 1.1 - 1


def turning(stroke):
    """The total turn along a stroke, in degrees, anticlockwise positive. A varied curl is drawn from its
    foot."""
    points = np.array(stroke)
    steps = np.diff(points, axis=0)
    return np.degrees(np.diff(np.unwrap(np.arctan2(steps[:, 1], steps[:, 0]))).sum())


def test_curls_vary_but_always_turn_their_own_way(definitions):
    """A right curl turns clockwise as it rises, and a left curl anticlockwise: never mirrored."""
    for name, direction in generate.CURLS.items():
        turns = []
        for seed in range(40):
            for amount in vary.AMOUNTS.values():
                drawn = stroke_varied("tengwar", name, definitions["tengwar"][name][0], seed, amount)
                turns += [direction * turning(stroke) for stroke in drawn]
        turns = np.array(turns)
        assert turns.min() > 0, name
        assert turns.max() > 200, name  # some very curly
        assert np.percentile(turns, 10) < 80, name  # and some hardly curled


def blurred(ink, centre=None):
    """Blurred, so a line moved a pixel or two still overlaps where it was, and moved so that the middle of
    its ink is at `centre`, if given."""
    ink = ndimage.gaussian_filter(ink, 2)
    if centre is not None:
        ink = ndimage.shift(ink, np.subtract(centre, ndimage.center_of_mass(ink)), order=1)
    return ink / np.linalg.norm(ink)


def nearer_own_than_mirror(ink, own, twin):
    """Whether a drawing is more like its own class's source than its mirror image's, both moved onto the
    drawing's middle, so that only their shapes are compared: a short stroke, such as certh 55a, moved a
    little can otherwise overlap its mirror image more, though it still slants its own way."""
    centre = ndimage.center_of_mass(ndimage.gaussian_filter(ink, 2))
    drawn = blurred(ink)
    return (drawn * blurred(own, centre)).sum() > (drawn * blurred(twin, centre)).sum()


@pytest.mark.parametrize(("name", "twin"), lookalikes.mirror_pairs())
def test_a_varied_glyph_stays_nearer_its_own_class_than_its_mirror_image(definitions, name, twin):
    runes = definitions["runes"]
    own = source(runes[name][0]).draw("runes", 2.5)
    other = source(runes[twin][0]).draw("runes", 2.5)
    for seed in range(10):
        drawn = render.draw(stroke_varied("runes", name, runes[name][0], seed), "runes", 2.5)
        assert nearer_own_than_mirror(drawn, own, other), (name, seed)
        # The measure tells a drawing really mirrored from its own class.
        mirrored = [[(1 - x, y) for x, y in s] for s in stroke_varied("runes", name, runes[name][0], seed)]
        assert not nearer_own_than_mirror(render.draw(mirrored, "runes", 2.5), own, other), (name, seed)
