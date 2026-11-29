# Stroke definitions

Every class the two networks learn, as the pen strokes that draw it, traced from a font. They are step 2 of the plan: the glyph generator draws its training pictures from them.

| File | Classes |
| --- | --- |
| [`runes.json`](runes.json) | the rune network's 68 shapes ([`reference/runes.csv`](../reference/runes.csv)) |
| [`tengwar.json`](tengwar.json) | the 40 Tengwar letters and 16 marks ([`reference/tengwar_letters.csv`](../reference/tengwar_letters.csv) and [`tengwar_marks.csv`](../reference/tengwar_marks.csv)) |
| [`OFL.txt`](OFL.txt) | the licence of the fonts they are traced from, which they keep (see below) |

## Format

Each class has a list of variants. Three classes have two: the s-hook, one for letters whose bow faces right (U+E058) and one for those whose bow faces left (U+E059), and yanta and hyarmen, without and with the serif at the foot of the right leg. A variant has:

- **`font`** and **`char`**: the font and code point it was traced from.
- **`strokes`**: a list of strokes, each a list of `[x, y]` points joined by straight lines. A stroke with one point is a dot.
- **`by_hand`**, if true: traced by hand, not by the tracer (see below).
- **`pair`**, for a doubled mark: the single mark it is made of.
- **`serif`**, if true: the variant keeps the font's serif.

Coordinates are in units of the letter body's height for Tengwar and of the rune's height for runes, with y up from the baseline. They sit on the board's guide lines, in [`reference/guide_lines.json`](../reference/guide_lines.json): each font's own baseline and letter heights are mapped onto the lines, zone by zone, so a stem reaches the line it should. Marks aren't stretched this way: they keep the font's size, since code places them beside their letter. x runs from the font's own origin, and the generator centres each glyph across its picture.

## Where each class comes from

- **Constructium**, for 62 of the 64 cirth, every Tengwar letter and every single mark. Its strokes are fairly even, so its centre lines trace cleanly.
- **Alco Sans**, for cirth 55a and 56a, which Constructium draws as wavy lines where the sources draw a short straight stroke.
- **Noto Sans Runic**, for the four runes with no certh of the same shape, which Constructium doesn't have.

The tracer ([`src/tengwar/trace.py`](../src/tengwar/trace.py)) thins each glyph to its centre lines and turns them into strokes. Rune strokes are also straightened, since runes have no curves. Run it again with:

```sh
uv run python -m tengwar.fonts     # download the fonts into fonts/
uv run python -m tengwar.strokes   # trace every class and rewrite runes.json and tengwar.json
uv run python -m tengwar.sheets    # draw the sheets for checking them, into data/samples/
```

`tracing-runes.png` and `tracing-tengwar.png` draw each class's strokes over its font glyph, to check the tracing by eye.

## Changes by hand

These are in [`src/tengwar/strokes.py`](../src/tengwar/strokes.py), so tracing again keeps them.

- **ᛱ, ᚣ and ᛇ** (`rune_k`, `rune_yr`, `rune_eoh`) are traced by hand from Noto Sans Runic's outlines. Its strokes are bold, and these runes' hooks and steps are hardly longer than a stroke is wide, which the tracer can't follow. Each stroke's centre is midway between its two edges, and each corner is where two strokes' centre lines cross.
- **Yanta and hyarmen** have a variant without the serif at the foot of Constructium's right leg, which the tracer takes for a stroke, and one with it, since writers draw both.
- **The doubled marks** are each drawn as two copies of the single mark, as the Free Tengwar Font Project treats them. Each copy is centred on one half of Constructium's doubled glyph.

## Licence

The fonts are under the SIL Open Font License 1.1. These strokes are traced from the fonts' outlines, so they are treated as derived from them. They keep the fonts' copyright lines and licence, in [`OFL.txt`](OFL.txt), rather than the MIT License of the rest of the repository. None of the three fonts has a Reserved Font Name.
