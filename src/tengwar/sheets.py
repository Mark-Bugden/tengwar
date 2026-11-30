"""Sample sheets, for checking the generator's pictures by eye.

`uv run python -m tengwar.sheets` writes PNG sheets into data/samples/, which git ignores:

- tracing-runes.png, tracing-tengwar.png: the traced strokes drawn over each font glyph, one colour per
  stroke, on the guide lines, to check the tracing.
- samples-runes.png, samples-tengwar.png: one row per class, with the clean font glyph and then eight
  random samples, each at the network's real 48×48 size and enlarged with the pixels visible. Each sample
  is one of the class's sources, named under it, with its strokes varied and warped.
- lookalikes.png: the same for pairs of classes that differ by a mirror, a stroke or a size.
- amounts.png: some classes varied by the low, medium and high amounts side by side. Each group of three
  columns shows the same three drawings, varied and warped more or less.
- marks.png: every Tengwar letter carrying random marks, placed in code, with the marks named under each.

`uv run python -m tengwar.sheets NAME ...` instead writes one sheet, check.png, for checking new classes:
their tracing, their samples, each beside the classes on the look-alikes sheet it is paired with, and, for a
Tengwar letter, its marks.

The guide lines are drawn faintly behind each picture; the network never sees them. The random seed is
fixed, so each run draws the same samples, and sheets from before and after a change can be compared.
"""

import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from . import generate, guides, marks, paths, reference, render, strokes, vary
from .fonts import FONTS

INK = (20, 20, 20)
PAPER = (255, 255, 255)
LINE = (150, 190, 235)  # the guide lines
GLYPH = (215, 215, 215)  # the font glyph under the traced strokes
COLOURS = [(220, 50, 47), (38, 139, 210), (133, 153, 0), (211, 54, 130), (203, 120, 0), (42, 161, 152)]


def label_font(size=13):
    for name in ("arial.ttf", "DejaVuSans.ttf", "Helvetica.ttc"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def line_rows(script, size):
    """The pixel rows of the guide lines in a picture `size` pixels tall."""
    top = guides.frame(script)[1]
    k = render.scale(script, size)
    return [(top - y) * k for y in guides.board_lines(script)]


def picture(ink, script, enlarge):
    """A 48×48 picture as an RGB image enlarged `enlarge` times, ink on paper with the guide lines behind."""
    size = ink.shape[0]
    big = np.kron(ink, np.ones((enlarge, enlarge)))
    image = Image.new("RGB", (size * enlarge, size * enlarge), PAPER)
    draw = ImageDraw.Draw(image)
    for row in line_rows(script, size * enlarge):
        draw.line([(0, row), (size * enlarge, row)], fill=LINE, width=1)
    base = np.asarray(image, dtype=np.float32)
    shaded = base * (1 - big[..., None]) + np.array(INK, dtype=np.float32) * big[..., None]
    return Image.fromarray(shaded.round().astype(np.uint8))


def font_lines_for(variant, script):
    font = FONTS[variant["font"]]
    encoding = None
    if script == "runes":
        encoding = "cirth" if strokes.codepoint(variant["char"]) >= 0xE000 else "runic"
    return font, guides.font_lines(font, script, encoding)


def tracing_cell(name, variant, script, size=200):
    """The font glyph in grey, with the traced strokes over it, one colour per stroke."""
    font, lines = font_lines_for(variant, script)
    point = strokes.codepoint(variant["char"])
    glyph, offset = render.draw_font(
        font, point, lines, script, size=size, stretch=not strokes.is_mark(point)
    )
    cell = Image.new("RGB", (size, size + 34), PAPER)
    base = np.asarray(cell, dtype=np.float32)[:size]
    base = base * (1 - glyph[..., None]) + np.array(GLYPH, dtype=np.float32) * glyph[..., None]
    cell.paste(Image.fromarray(base.round().astype(np.uint8)), (0, 0))
    draw = ImageDraw.Draw(cell)
    for row in line_rows(script, size):
        draw.line([(0, row), (size, row)], fill=LINE, width=1)
    k = render.scale(script, size)
    top = guides.frame(script)[1]
    for index, stroke in enumerate(variant["strokes"]):
        colour = COLOURS[index % len(COLOURS)]
        points = [(offset + x * k, (top - y) * k) for x, y in stroke]
        if len(points) > 1:
            draw.line(points, fill=colour, width=2)
        for px, py in points:
            draw.ellipse([px - 2.5, py - 2.5, px + 2.5, py + 2.5], fill=colour)
    text = label_font(12)
    draw.text((4, size + 2), name, fill=INK, font=text)
    source = (
        variant["font"]
        + " "
        + variant["char"]
        + (f", as a pair of {variant['pair']}" if "pair" in variant else "")
    )
    source += ", traced by hand" if variant.get("by_hand") else ""
    source += ", with its serif" if variant.get("serif") else ""
    draw.text((4, size + 17), source, fill=(110, 110, 110), font=label_font(10))
    return cell


def grid(cells, columns, gap=6):
    width, height = cells[0].size
    rows = (len(cells) + columns - 1) // columns
    sheet = Image.new("RGB", (columns * (width + gap) + gap, rows * (height + gap) + gap), (235, 235, 235))
    for i, cell in enumerate(cells):
        r, c = divmod(i, columns)
        sheet.paste(cell, (gap + c * (width + gap), gap + r * (height + gap)))
    return sheet


def tracing_sheet(script):
    cells = []
    for name, variants in strokes.load(script).items():
        cells += [tracing_cell(name, variant, script) for variant in variants]
    return grid(cells, 8)


ENLARGE = 3


def sample_cell(ink, script, caption, lines=1):
    """One picture enlarged with its pixels visible, then at its real size, over the guide lines, with a
    caption of up to `lines` lines."""
    big, small = picture(ink, script, ENLARGE), picture(ink, script, 1)
    cell = Image.new("RGB", (big.width + 8 + small.width, big.height + 4 + 12 * lines), PAPER)
    cell.paste(big, (0, 0))
    cell.paste(small, (big.width + 8, big.height - small.height))
    draw = ImageDraw.Draw(cell)
    for i, line in enumerate(wrapped(caption, cell.width - 4, label_font(10))[:lines]):
        draw.text((2, big.height + 2 + 12 * i), line, fill=(110, 110, 110), font=label_font(10))
    return cell


def wrapped(text, width, font):
    """The text broken into lines no wider than `width` pixels."""
    lines, line = [], ""
    for word in text.split():
        if line and font.getlength(f"{line} {word}") > width:
            lines.append(line)
            line = word
        else:
            line = f"{line} {word}".strip()
    return [*lines, line]


def label_cell(name, script, height, width=190):
    """The class's name, its rune if it has one, its shape in words, and any font pen matching left out."""
    row = notes(script)[name]
    cell = Image.new("RGB", (width, height), PAPER)
    draw = ImageDraw.Draw(cell)
    draw.text((6, 6), name, fill=INK, font=label_font(14))
    if row.get("runic"):
        rune_font = ImageFont.truetype(str(FONTS["Noto Sans Runic"].path), 18)
        draw.text((width - 30, 4), row["runic"], fill=INK, font=rune_font)
    left_out = [d[2] for d in generate.dropped if d[0] == script and d[1] == name]
    text = row["shape"] + (
        ". Left out, as the trace doesn't follow the glyph: " + ", ".join(left_out) if left_out else ""
    )
    y, line = 28, ""
    for word in text.split():
        if label_font(11).getlength(f"{line} {word}") > width - 12:
            draw.text((6, y), line, fill=(110, 110, 110), font=label_font(11))
            line, y = word, y + 14
        else:
            line = f"{line} {word}".strip()
    draw.text((6, y), line, fill=(110, 110, 110), font=label_font(11))
    return cell


def notes(script):
    rows = reference.runes() if script == "runes" else reference.tengwar_letters() + reference.tengwar_marks()
    return {row["class"]: row for row in rows}


def clean_cell(name, script):
    """The class's font glyph, filled, from the font its stroke definition is traced from."""
    variant = strokes.load(script)[name][0]
    font, lines = font_lines_for(variant, script)
    point = strokes.codepoint(variant["char"])
    clean, _ = render.draw_font(font, point, lines, script, stretch=not strokes.is_mark(point))
    return sample_cell(clean, script, f"font glyph: {variant['font']}")


def row_of(name, script, cells, x0=190):
    height = cells[0].height
    row = Image.new("RGB", (x0 + len(cells) * (cells[0].width + 10), height + 8), PAPER)
    row.paste(label_cell(name, script, height), (0, 4))
    for i, cell in enumerate(cells):
        row.paste(cell, (x0 + i * (cell.width + 10), 4))
    return row


def sample_row(name, script, count=8):
    """A class's row: its name, the clean font glyph, then `count` random samples, the same each run."""
    rng = generate.random(script, name)
    cells = [clean_cell(name, script)]
    for _ in range(count):
        ink, source = generate.sample(script, name, rng)
        cells.append(sample_cell(ink, script, source.label))
    return row_of(name, script, cells)


def stack(rows, gaps=None):
    """Rows one under another, with a grey rule between them, and a wider gap where `gaps` says."""
    gaps = gaps or [2] * len(rows)
    width = max(row.width for row in rows)
    sheet = Image.new("RGB", (width, sum(row.height for row in rows) + sum(gaps)), (225, 225, 225))
    y = 0
    for row, gap in zip(rows, gaps, strict=True):
        sheet.paste(row, (0, y))
        y += row.height + gap
    return sheet


def samples_sheet(script):
    return stack([sample_row(name, script) for name in generate.classes(script)])


# Pairs of classes that differ by a mirror, a stroke or a size, for the look-alikes sheet.
LOOKALIKES = [
    ("runes", "certh_01", "certh_03"),
    ("runes", "certh_08", "certh_10"),
    ("runes", "certh_13", "certh_15"),
    ("runes", "certh_29", "certh_30"),
    ("runes", "certh_34", "certh_35"),
    ("runes", "certh_40", "certh_41"),
    ("runes", "certh_55", "certh_56"),
    ("runes", "certh_55a", "certh_56a"),
    ("runes", "certh_57", "certh_58"),
    ("runes", "certh_31", "certh_32"),
    ("runes", "certh_38", "rune_stan"),
    ("runes", "certh_13", "rune_k"),
    ("runes", "certh_48", "rune_yr"),
    ("tengwar", "short_carrier", "long_carrier"),
    ("tengwar", "yanta", "hyarmen"),
    ("tengwar", "ore", "thule"),
    ("tengwar", "vala", "formen"),
    ("tengwar", "ure", "osse"),
]


def lookalikes_sheet():
    rows, gaps = [], []
    for script, a, b in LOOKALIKES:
        rows += [sample_row(a, script), sample_row(b, script)]
        gaps += [2, 24]
    return stack(rows, gaps)


# Classes for the amounts sheet: a join of each kind, curves, a closed loop, a crossing, the height pairs'
# letters, and the curls and other marks.
AMOUNT_CLASSES = [
    ("runes", "certh_01"),
    ("runes", "certh_13"),
    ("runes", "certh_33"),
    ("runes", "certh_37"),
    ("runes", "certh_44"),
    ("runes", "certh_48"),
    ("tengwar", "tinco"),
    ("tengwar", "parma"),
    ("tengwar", "ando"),
    ("tengwar", "vala"),
    ("tengwar", "formen"),
    ("tengwar", "romen"),
    ("tengwar", "silme"),
    ("tengwar", "ure"),
    ("tengwar", "yanta"),
    ("tengwar", "hyarmen"),
    ("tengwar", "right_curl"),
    ("tengwar", "left_curl"),
    ("tengwar", "double_right_curl"),
    ("tengwar", "breve"),
]


def amounts_sheet(count=3):
    """Each class varied by each amount, the same `count` drawings in each group of columns."""
    rows = []
    for script, name in AMOUNT_CLASSES:
        cells = []
        for amount in vary.AMOUNTS.values():
            for column in range(count):
                ink, source = generate.sample(script, name, generate.random(script, name, column), amount)
                cells.append(sample_cell(ink, script, source.label))
        rows.append(row_of(name, script, cells))
    width = rows[0].width
    header = Image.new("RGB", (width, 30), PAPER)
    draw = ImageDraw.Draw(header)
    group = count * (cells[0].width + 10)
    for i, (label, amount) in enumerate(vary.AMOUNTS.items()):
        draw.text(
            (190 + i * group + 4, 6),
            f"{label.capitalize()} (amount {amount:g})",
            fill=INK,
            font=label_font(16),
        )
    return stack([header, *rows], [6] + [2] * len(rows))


# Short names for the marks, for the captions on the marks sheet.
MARK_NAMES = {
    "three_dots": "3 dots",
    "two_dots": "2 dots",
    "double_acute": "2 acutes",
    "double_right_curl": "2 right curls",
    "double_left_curl": "2 left curls",
    "two_dots_below": "2 dots below",
    "hook": "s-hook",
}


def marks_row(letter, count=8):
    """A letter's row on the marks sheet: the clean font glyph, then `count` pictures with random marks,
    each carrying at least one, the same each run."""
    rng = generate.random("marks", letter)
    cells = [clean_cell(letter, "tengwar")]
    for _ in range(count):
        chosen = {}
        while not chosen:
            chosen = generate.random_marks(letter, rng)
        ink, used = generate.sample_marked(letter, chosen, rng)
        names = [MARK_NAMES.get(name, name.replace("_", " ")) for p, name in chosen.items() if p in used]
        names = names or ["no room for the marks"]
        cells.append(sample_cell(ink, "tengwar", ", ".join(names), lines=2))
    return row_of(letter, "tengwar", cells)


def marks_sheet():
    """Every Tengwar letter carrying random marks, placed in code."""
    return stack([marks_row(letter) for letter in marks.letters()])


def heading(text, width):
    image = Image.new("RGB", (width, 34), PAPER)
    ImageDraw.Draw(image).text((8, 8), text, fill=INK, font=label_font(16))
    return image


def check_sheet(names):
    """New classes, for checking: each one's tracing, then its samples, each followed by those of the
    classes it is paired with on the look-alikes sheet, then each Tengwar letter's marks."""
    script_of = {name: script for script in ("runes", "tengwar") for name in strokes.load(script)}
    tracing = grid(
        [
            tracing_cell(name, v, script_of[name])
            for name in names
            for v in strokes.load(script_of[name])[name]
        ],
        8,
    )
    samples = []
    for name in names:
        samples.append(sample_row(name, script_of[name]))
        for script, a, b in LOOKALIKES:
            if name in (a, b):
                samples.append(sample_row(b if name == a else a, script))
    marked = [marks_row(name) for name in names if name in marks.letters()]
    width = max(image.width for image in [tracing, *samples, *marked])
    parts = [heading("The traced strokes, one colour each, over the font glyph", width), tracing]
    parts += [heading("Samples, with the classes each is easily mistaken for", width), *samples]
    if marked:
        parts += [heading("Carrying random marks", width), *marked]
    return stack(parts)


def main(argv=None):
    names = sys.argv[1:] if argv is None else argv
    paths.SAMPLES.mkdir(parents=True, exist_ok=True)
    if names:
        out = paths.SAMPLES / "check.png"
        check_sheet(names).save(out)
        print(f"wrote {out.relative_to(paths.ROOT)}")
        return 0
    sheets = {}
    for script in ("runes", "tengwar"):
        sheets[f"tracing-{script}"] = tracing_sheet
        sheets[f"samples-{script}"] = samples_sheet
    for name, make in sheets.items():
        out = paths.SAMPLES / f"{name}.png"
        make(name.split("-")[1]).save(out)
        print(f"wrote {out.relative_to(paths.ROOT)}")
    for name, make in (("lookalikes", lookalikes_sheet), ("amounts", amounts_sheet), ("marks", marks_sheet)):
        out = paths.SAMPLES / f"{name}.png"
        make().save(out)
        print(f"wrote {out.relative_to(paths.ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
