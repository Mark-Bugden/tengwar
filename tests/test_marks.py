"""Checks on placing the Tengwar marks on their letters (marks.py) and on choosing them (generate.py).

The fonts' places need the fonts, which git ignores, so most checks give the places by hand; the check on the
fonts' own places runs only where the fonts have been downloaded.
"""

import numpy as np
import pytest

from tengwar import generate, guides, marks, render
from tengwar.fonts import FONTS

PEN = guides.GUIDES["pen"] / render.scale("tengwar")
STEM = [[(0.2, 0.0), (0.2, 1.0)], [(0.2, 1.0), (0.8, 1.0)], [(0.8, 1.0), (0.8, 0.0)]]  # a short Π
CUP = [[(0.2, 1.0), (0.2, 0.0)], [(0.2, 0.0), (0.8, 0.0)], [(0.8, 0.0), (0.8, 1.0)]]  # a short ⊔
BAR = [[(0.0, 0.0), (0.3, 0.0)]]
DOTS = [[(0.0, 0.0)], [(0.2, 0.0)]]


def place(height, across=0.5):
    return [marks.Place("hand", across, height)]


def heights(drawn, start):
    """The heights of the strokes from `start` on: the marks after the letter's strokes."""
    return np.array([y for stroke in drawn[start:] for _, y in stroke])


def test_a_mark_above_clears_the_letter_even_where_the_font_puts_it_too_low():
    for seed in range(10):
        drawn, left_out = marks.composed(
            "tinco", STEM, {"above": BAR}, generate.random("above", seed), places_={"above": place(0.9)}
        )
        assert not left_out
        assert heights(drawn, len(STEM)).min() >= 1.0 + PEN + marks.CLEAR - 1e-9


def test_a_mark_below_clears_the_letter():
    for seed in range(10):
        drawn, _ = marks.composed(
            "tinco", CUP, {"below": DOTS}, generate.random("below", seed), places_={"below": place(0.1)}
        )
        assert heights(drawn, len(CUP)).max() <= 0.0 - PEN - marks.CLEAR + 1e-9


def test_stacked_marks_ink_doesnt_touch():
    tall = [[(0.0, 0.0), (0.1, 0.3)]]
    for seed in range(10):
        drawn, _ = marks.composed(
            "tinco",
            STEM,
            {"above": tall, "bar_above": BAR},
            generate.random("stack", seed),
            places_={"above": place(1.15)},
        )
        first, second = (heights(drawn[i : i + 1], 0) for i in (len(STEM), len(STEM) + 1))
        lower, upper = sorted([first, second], key=np.min)
        assert lower.max() + PEN + marks.GAP[0] * 0.99 <= upper.min()  # the gap between the edges of the ink


def test_the_bar_above_goes_next_to_the_letter_and_the_vowel_mark_above_it():
    """As Tecendil writes "ant": the three dots over the bar over tinco."""
    three_dots = [[(0.0, 0.0)], [(0.2, 0.0)], [(0.1, 0.15)]]
    for seed in range(10):
        for near in ("bar_above", "hook_above"):
            drawn, _ = marks.composed(
                "tinco",
                STEM,
                {"above": three_dots, near: BAR},
                generate.random("order", near, seed),
                places_={"above": place(1.15)},
            )
            added = drawn[len(STEM) :]
            bar = [s for s in added if len(s) == 2]
            dots = [s for s in added if len(s) == 1]
            assert len(bar) == 1 and len(dots) == 3
            assert heights(bar, 0).max() < heights(dots, 0).min()


def test_a_mark_goes_in_a_notch_that_has_room_and_above_the_letter_if_not():
    """As on upright silme: a bowl, with a stroke rising beside it and curling over."""
    bowl = [[(0.1, 0.9), (0.1, 0.0), (0.7, 0.0), (0.7, 1.7), (0.2, 1.7)]]
    drawn, _ = marks.composed(
        "silme", bowl, {"above": DOTS}, generate.random("notch"), amount=0, places_={"above": place(1.1, 0.3)}
    )
    dots = heights(drawn, 1)
    assert 0.9 + PEN + marks.CLEAR - 1e-9 <= dots.min() and dots.max() <= 1.7 - PEN - marks.CLEAR + 1e-9
    low_curl = [[(0.1, 0.9), (0.1, 0.0), (0.7, 0.0), (0.7, 1.2), (0.2, 1.2)]]
    drawn, _ = marks.composed(
        "silme",
        low_curl,
        {"above": DOTS},
        generate.random("notch"),
        amount=0,
        places_={"above": place(1.1, 0.3)},
    )
    assert heights(drawn, 1).min() >= 1.2 + PEN + marks.CLEAR - 1e-9  # no room in the notch, so above


def test_a_bar_inside_a_letter_goes_between_its_top_and_bottom_and_may_cross_its_sides():
    u = [[(0.0, 1.0), (0.8, 1.0)], [(0.1, 1.0), (0.1, 0.0), (0.7, 0.0), (0.7, 1.0)]]  # lambe as a U, flat top
    for seed in range(5):
        drawn, left_out = marks.composed(
            "lambe",
            u,
            {"bar_below": BAR},
            generate.random("inside", seed),
            places_={"inside": place(0.45, 0.5)},
        )
        bar = heights(drawn, len(u))
        assert not left_out and 0.0 + PEN + marks.CLEAR - 1e-9 <= bar.min() and bar.max() <= 1.0 - PEN


def test_a_mark_with_no_room_in_the_picture_is_left_out():
    top = guides.frame("tengwar")[1]
    tall = [[(0.2, 0.0), (0.2, top - 0.1)]]
    drawn, left_out = marks.composed(
        "tinco", tall, {"above": BAR}, generate.random("room"), places_={"above": place(1.2)}
    )
    assert left_out == {"above"} and len(drawn) == 1


def test_the_hook_hangs_from_the_letters_ink():
    bow = [[(0.2, 0.0), (0.2, 1.0)], [(0.2, 1.0), (0.7, 0.8), (0.8, 0.4), (0.5, 0.1)]]
    hook = [[(0.0, 0.0), (0.3, 0.0), (0.35, -0.3), (0.1, -0.5)]]
    for seed in range(5):
        drawn, _ = marks.composed(
            "tinco",
            bow,
            {"hook": hook},
            generate.random("hook", seed),
            places_={"hook": place(0.12, across=0.9)},
            hook_end=np.array([0.0, 0.0]),
        )
        attached = np.array(drawn[-1][0])
        ink = np.concatenate([marks.densified(np.array(s), 0.01) for s in bow])
        assert np.linalg.norm(ink - attached, axis=1).min() < 0.02


def test_the_letters_with_a_bow_and_the_short_carrier_carry_the_hook():
    assert len(marks.HOOK_LETTERS) == 31 and "short_carrier" in marks.HOOK_LETTERS
    assert "long_carrier" not in marks.HOOK_LETTERS and "silme" not in marks.HOOK_LETTERS


def test_letters_whose_bow_faces_left_take_the_hooks_second_form():
    assert marks.hook_form("tinco") == 0xE058 and marks.hook_form("ando") == 0xE058
    assert marks.hook_form("calma") == 0xE059 and marks.hook_form("unque") == 0xE059


def test_random_marks_keep_the_rules():
    seen = set()
    for letter in marks.letters():
        rng = generate.random("rules", letter)
        for _ in range(40):
            chosen = generate.random_marks(letter, rng)
            seen.update(chosen.values())
            for position, name in chosen.items():
                assert marks.positions()[name] == position
            if "hook" in chosen:
                assert letter in marks.HOOK_LETTERS
                assert "below" not in chosen and "bar_below" not in chosen
            assert not ("bar_above" in chosen and "hook_above" in chosen)
    assert seen == set(marks.positions())  # every mark turns up


@pytest.mark.skipif(not FONTS["Alcarin Tengwar"].path.exists(), reason="the fonts aren't downloaded")
def test_the_fonts_place_marks_on_every_letter():
    places = marks.places()
    for letter in marks.letters():
        assert len(places[(letter, "above")]) >= len(marks.ANCHOR_FONTS)
        assert len(places[(letter, "below")]) >= len(marks.ANCHOR_FONTS) - 1
        assert len(places[(letter, "hook")]) == len(marks.HOOK_FONTS)
    assert places[("lambe", "inside")] and all(0 < p.height < 1 for p in places[("lambe", "inside")])
    for p in places[("tinco", "above")]:
        assert 1.0 < p.height < 1.3 and 0.3 < p.across < 0.7
    for p in places[("ore", "below")]:
        assert -0.3 < p.height < 0.0
