"""Reading the hand-checked tables in reference/: the networks' classes and the reading tables."""

import csv

from . import paths


def read_csv(name, folder=paths.REFERENCE):
    with open(folder / name, encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def runes():
    """The rune network's classes: every shape in the Hobbit and Erebor tables, shared shapes once."""
    return read_csv("runes.csv")


def hobbit():
    """The Anglo-Saxon runes as The Hobbit uses them."""
    return read_csv("hobbit.csv")


def erebor():
    """The Cirth with their Erebor values."""
    return read_csv("erebor.csv")


def tengwar_letters():
    return read_csv("tengwar_letters.csv")


def tengwar_marks():
    return read_csv("tengwar_marks.csv")
