"""The board's guide lines, and placing each font's glyphs on them.

reference/guide_lines.json holds the lines, in units of the letter body's height for Tengwar and the
rune's height for runes, with y up from the baseline. The 48×48 picture shows the strip of the board
between the frame's bottom and top, so a glyph keeps its size and height on the lines.

Each font has its own lines: its baseline, and the heights its letters reach. They are measured from
its glyphs, and a font's coordinates are mapped onto the board's lines zone by zone, as a writer fits
the stems of each letter to the lines of an exercise book. Across the zones, x keeps the scale of the
letter body (Tengwar) or the rune (runes). Tengwar marks are not stretched (see FontLines.to_board).
"""

import json
from dataclasses import dataclass
from functools import cache

import numpy as np

from . import paths, reference

with open(paths.REFERENCE / "guide_lines.json", encoding="utf-8") as file:
    GUIDES = json.load(file)

SIZE = GUIDES["size"]


def board_lines(script):
    """The board's lines for a script, bottom to top."""
    return sorted(GUIDES[script]["lines"].values())


def frame(script):
    return GUIDES[script]["frame"]["bottom"], GUIDES[script]["frame"]["top"]


def codepoint(text):
    return int(text[2:], 16)


@cache
def reference_glyphs():
    letters = {row["class"]: codepoint(row["ftf"]) for row in reference.tengwar_letters()}
    runes = {row["class"]: row for row in reference.runes()}
    return letters, runes


@dataclass(frozen=True)
class FontLines:
    """A font's own lines for one script, in font units, bottom to top, matching board_lines(script)."""

    lines: tuple
    script: str

    @property
    def unit(self):
        """The font units in one board unit: the height of the letter body, or of a rune."""
        base = self.lines.index(self.base)
        return self.lines[base + 1] - self.base

    @property
    def base(self):
        return self.lines[1] if self.script == "tengwar" else self.lines[0]

    def to_board(self, x, y, stretch=True):
        """Font units to board units. Without `stretch`, y keeps the letter body's scale throughout, as a
        mark does: its place is set in code beside its letter, and only its size and shape count."""
        x = np.asarray(x, dtype=float) / self.unit
        y = np.asarray(y, dtype=float)
        if not stretch:
            return x, (y - self.base) / self.unit
        return x, piecewise(y, self.lines, board_lines(self.script))

    def to_font_y(self, y, stretch=True):
        """Board units to font units, for y."""
        y = np.asarray(y, dtype=float)
        if not stretch:
            return self.base + y * self.unit
        return piecewise(y, board_lines(self.script), self.lines)


def piecewise(y, source, target):
    """Map y linearly within each zone between lines, and beyond the outer lines at the outer zones' scale."""
    source, target = np.asarray(source, dtype=float), np.asarray(target, dtype=float)
    zone = np.clip(np.searchsorted(source, y) - 1, 0, len(source) - 2)
    scale = (target[zone + 1] - target[zone]) / (source[zone + 1] - source[zone])
    return target[zone] + (y - source[zone]) * scale


SHORT = ["ore", "vala", "anna", "vilya", "numen", "malta", "noldo", "nwalme"]
UP = ["thule", "formen", "harma", "hwesta", "anto", "ampa", "anca", "unque"]
DOWN = ["tinco", "parma", "calma", "quesse", "ando", "umbar", "anga", "ungwe"]


@cache
def font_lines(font, script, encoding=None):
    """Measure a font's lines from its glyphs' ink.

    Tengwar: the baseline and body from the letters with a short stem, the ascender from the tops of
    those with a stem up, and the descender from the feet of those with a stem down, each the median.
    Runes: the foot and top of the single stem, certh 39 or ᛁ. `encoding` is "cirth" or "runic", for a
    rune font, saying which code points its runes are at.
    """
    letters, runes = reference_glyphs()
    if script == "tengwar":
        bottom = lambda names: float(np.median([font.bounds(letters[n])[1] for n in names]))  # noqa: E731
        top = lambda names: float(np.median([font.bounds(letters[n])[3] for n in names]))  # noqa: E731
        return FontLines((bottom(DOWN), bottom(SHORT), top(SHORT), top(UP)), script)
    stem = runes["certh_39"]
    point = codepoint(stem["cirth"]) if encoding == "cirth" else ord(stem["runic"])
    _, ymin, _, ymax = font.bounds(point)
    return FontLines((ymin, ymax), script)
