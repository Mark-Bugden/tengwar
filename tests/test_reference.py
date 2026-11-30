"""Checks on the hand-checked tables in reference/: the classes and reading tables agree with each other."""

import re
import string
from collections import Counter

import pytest

from tengwar import reference

CODE_POINTS = re.compile(r"U\+[0-9A-F]{4}( U\+[0-9A-F]{4})*")


@pytest.fixture(scope="module")
def runes():
    return reference.runes()


@pytest.fixture(scope="module")
def hobbit():
    return reference.hobbit()


@pytest.fixture(scope="module")
def erebor():
    return reference.erebor()


@pytest.fixture(scope="module")
def letters():
    return reference.tengwar_letters()


@pytest.fixture(scope="module")
def marks():
    return reference.tengwar_marks()


def code_points(cell):
    assert CODE_POINTS.fullmatch(cell), cell
    return [int(part[2:], 16) for part in cell.split()]


def assert_unique(values):
    repeated = [value for value, count in Counter(values).items() if count > 1]
    assert not repeated, repeated


# The rune network


def test_there_are_68_rune_shapes_each_described_once(runes):
    assert len(runes) == 68
    assert_unique(row["class"] for row in runes)
    assert all(row["shape"] for row in runes)


def test_each_certh_has_its_number_and_its_code_point(runes):
    cirth = [row for row in runes if row["certh"]]
    assert len(cirth) == 64
    for row in cirth:
        number, form = re.fullmatch(r"(\d+)(a?)", row["certh"]).groups()
        assert row["class"] == f"certh_{int(number):02}{form}"
        assert 0xE080 <= code_points(row["cirth"])[0] <= 0xE0C1
    assert_unique(row["cirth"] for row in cirth)


def test_the_four_runes_with_no_certh_twin_are_named_after_their_character(runes):
    names = {row["class"]: row["runic"] for row in runes if not row["certh"]}
    assert names == {"rune_k": "ᛱ", "rune_yr": "ᚣ", "rune_stan": "ᛥ", "rune_eoh": "ᛇ"}
    assert not any(row["cirth"] for row in runes if not row["certh"])


def test_each_runic_twin_is_one_rune_from_the_runic_block(runes):
    twins = [row["runic"] for row in runes if row["runic"]]
    assert len(twins) == 31  # 27 cirth with a twin, and the four runes with none
    assert all(len(rune) == 1 and 0x16A0 <= ord(rune) <= 0x16F8 for rune in twins)
    assert_unique(twins)


@pytest.mark.parametrize("table", ["hobbit", "erebor"])
def test_each_reading_table_reads_known_shapes_once(runes, table, request):
    rows = request.getfixturevalue(table)
    classes = {row["class"] for row in runes}
    assert_unique(row["class"] for row in rows)
    assert {row["class"] for row in rows} <= classes
    assert all(row["value"] for row in rows)


def test_every_shape_is_read_by_one_table_or_both(runes, hobbit, erebor):
    read = {row["class"] for row in hobbit} | {row["class"] for row in erebor}
    assert read == {row["class"] for row in runes}


def test_the_hobbit_table_shows_each_rune_and_reads_it_one_way(runes, hobbit):
    assert len(hobbit) == 29
    twin = {row["class"]: row["runic"] for row in runes}
    assert all(row["rune"] == twin[row["class"]] for row in hobbit)
    assert_unique(row["value"] for row in hobbit)


def test_the_hobbit_runes_write_every_letter_but_q(hobbit):
    written = {letter for row in hobbit for letter in [row["value"], *row["also"].split()]}
    assert set(string.ascii_lowercase) - written == {"q"}  # q is written cw


def test_25_hobbit_runes_have_the_shape_of_a_certh(hobbit, erebor):
    assert sum(row["class"].startswith("certh_") for row in hobbit) == 25
    shared = {row["class"] for row in hobbit} & {row["class"] for row in erebor}
    assert len(shared) == 23  # the other two, certh_32 and certh_51a, have no Erebor value


def test_the_erebor_table_has_62_cirth(erebor):
    assert len(erebor) == 62
    left_out = {"certh_32", "certh_49", "certh_59"}
    assert not left_out & {row["class"] for row in erebor}


# The Tengwar network


def test_there_are_45_tengwar_letters_in_four_groups(letters):
    assert len(letters) == 45
    groups = Counter(row["group"] for row in letters)
    assert groups == {"primary": 24, "additional": 13, "carrier": 2, "extended": 6}
    assert_unique(row["class"] for row in letters)
    assert all(row["shape"] for row in letters)


def test_the_tengwar_letters_have_their_free_tengwar_code_points(letters):
    points = [code_points(row["ftf"]) for row in letters]
    assert all(len(p) == 1 and 0xE000 <= p[0] <= 0xE032 for p in points)
    assert_unique(p[0] for p in points)
    primary = [code_points(row["ftf"])[0] for row in letters if row["group"] == "primary"]
    assert primary == list(range(0xE000, 0xE018))


def test_there_are_16_tengwar_marks_in_six_positions(marks):
    assert len(marks) == 16
    assert_unique(row["class"] for row in marks)
    assert Counter(row["position"] for row in marks) == {
        "above": 10,
        "bar_above": 1,
        "hook_above": 1,
        "bar_below": 1,
        "below": 2,
        "hook": 1,
    }
    assert all(row["shape"] for row in marks)


def test_the_tengwar_marks_have_their_free_tengwar_code_points(marks):
    points = [point for row in marks for point in code_points(row["ftf"])]
    assert all(0xE040 <= point <= 0xE05F for point in points)
    assert_unique(points)
