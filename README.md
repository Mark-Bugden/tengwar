# Reading the Runes

One browser demo that recognises hand-drawn Tengwar and both kinds of Tolkien's runes, and shows each predicted glyph with its English equivalent.

The title and the slug, `tengwar`, are both open questions in the plan.

**Status:** set up, as of December 2026. The demo is a stub with a drawing board, which shows the guide lines but recognises nothing yet. Both networks are trained on synthetic pictures. The demo turns a drawing into the networks' picture, and carries both networks, which its JavaScript runs as PyTorch does, though it doesn't show their answers yet. Mark has drawn the test set on the collection page: 556 glyphs, since the 9 carrying the hook above, a mark now removed, were taken out. Trained on more varied pictures, the networks read 94.1% of his runes and 94.0% of his Tengwar letters right, up from 90.9% and 92.6%, though the marks above his Tengwar are read worse than before. The plan, the decisions so far and the milestones are in [docs/plan.md](docs/plan.md), which records how far the build has got.

## Repository layout

| Path | What it is |
| --- | --- |
| [`demo/`](demo/) | The interactive demo for [mark-bugden.com](https://mark-bugden.com/), built with [demo-kit](https://github.com/Mark-Bugden/demo-kit). Its README explains how to run and build it. Also the collection page for Mark's drawings, `demo/collect/`, which runs only on his machine and never goes into the bundle. |
| [`reference/`](reference/) | The hand-checked tables from step 1: the shapes each network learns, and the reading tables for The Hobbit's runes and the Erebor Cirth. Its README gives the sources. Also the board's guide lines, which the generator and the board share; the demo keeps a copy, which a test keeps the same. |
| [`strokes/`](strokes/) | Every class as pen strokes, traced from fonts, for the glyph generator. Its README says how they were made. |
| [`src/tengwar/`](src/tengwar/) | Python: the glyph generator (step 2), the networks' training and export (step 3), the collection page's prompts and the scoring of Mark's drawings (step 4), and a loader for `reference/`. |
| [`drawings/`](drawings/) | Mark's hand-drawn glyphs, the test set and the fine-tuning set, kept apart. Its README gives the file format. |
| [`tests/`](tests/) | Python tests, and a fixture of drawings and their pictures that the demo's tests share. |
| [`docs/`](docs/) | The plan, and notes on the Tengwar modes for step 8. |

## Running the tests

The Python side uses [uv](https://docs.astral.sh/uv/):

```sh
uv sync
uv run pytest
```

The demo's tests use Node's own test runner:

```sh
cd demo
npm test
```

## Drawing the hand-drawn set

The collection page shows which glyph to draw, with a model of it beside the board, and saves each drawing into [`drawings/`](drawings/) as soon as it's done. The list of what to draw is committed in [`drawings/test/prompts.json`](drawings/test/prompts.json). Each prompt's model is traced from the fonts, so download those first, then add the models (about 20 seconds) and start the page:

```sh
uv run python -m tengwar.fonts
uv run python -m tengwar.collect
cd demo
npm run collect
```

It opens at `http://localhost:5173/collect/`, and only this machine can reach it. Choose Runes or Tengwar in the rail, draw the glyph shown, and press Enter or "Save and next". "Take back the last" removes the last drawing saved, to draw it again. The page carries on where it left off, and the drawings are committed like any other change.

## Training the networks

PyTorch is in an optional group, since CI doesn't train. The pictures are drawn from the fonts, so download them first:

```sh
uv sync --group model
uv run python -m tengwar.fonts
uv run python -m tengwar.train runes
uv run python -m tengwar.train tengwar
```

It writes the training pictures, the network, its scores and its exported weights into `data/`, which git ignores. `uv run python -m tengwar.measure` then scores the exported networks on Mark's test drawings, in seconds, and `uv run python -m tengwar.lookalikes` counts how often they mix up the mirror-image cirth and the Tengwar letters that differ in height, on each set of validation pictures kept. `uv run python -m tengwar.export` copies the exported networks into the demo, `demo/public/model/`, and `uv run python tests/test_forward.py` then records PyTorch's answers with them, for the demo's tests. `--hold-out FONT` trains without one font's pictures instead, and scores the network on them, to see how well it reads a font it has never seen.

## Fonts and tools

Every font and tool used to make the training data or the demo's glyph outlines goes here, with its licence and where to get it.

No font is committed. `uv run python -m tengwar.fonts` downloads them into `fonts/`, which git ignores, from the pinned addresses in [`src/tengwar/fonts.py`](src/tengwar/fonts.py), and checks each file against its recorded SHA-256 hash. Every one allows redistribution.

| Font | Version | Scripts | Licence | Used for | Where |
| --- | --- | --- | --- | --- | --- |
| Noto Sans Runic | 2.002 | Runes | SIL Open Font License 1.1 | Stroke definitions of four runes; training pictures | [notofonts/runic](https://github.com/notofonts/runic) |
| BabelStone Runic | 7.004 | Runes | SIL Open Font License 1.1; "BabelStone" is a Reserved Font Name | Training pictures | [babelstone.co.uk](https://babelstone.co.uk/Fonts/Runic.html) |
| Constructium | 2026.09.21 | Tengwar, Cirth | SIL Open Font License 1.1 | Most stroke definitions; training pictures; where marks go on letters | [kreativekorp/open-relay](https://github.com/kreativekorp/open-relay) |
| Alco Sans | 2026.09.21 | Runes, Tengwar, Cirth | SIL Open Font License 1.1 | Stroke definitions of cirth 55a and 56a; training pictures; where marks go on letters | [kreativekorp/open-relay](https://github.com/kreativekorp/open-relay) |
| Alcarin Tengwar | 0.83 | Tengwar | SIL Open Font License 1.1; "Alcarin" is a Reserved Font Name | Training pictures; where marks go on letters | [Tosche/Alcarin-Tengwar](https://github.com/Tosche/Alcarin-Tengwar) |
| Tengwar Formal CSUR | 1.1 | Tengwar | SIL Open Font License 1.1; "Tengwar Formal" is a Reserved Font Name | Training pictures | [Free Tengwar Font Project](https://sourceforge.net/projects/freetengwar/files/TengwarFont/) |
| Tengwar Telcontar | 0.08 | Tengwar | GPL 3 or later, with a font exception | Training pictures | [Free Tengwar Font Project](https://sourceforge.net/projects/freetengwar/files/TengwarFont/) |
| FreeMonoTengwar | 2013-07-21 | Tengwar, runes | GPL 3 or later, with a font exception | Training pictures | [Free Tengwar Font Project](https://sourceforge.net/projects/freetengwar/files/TengwarFont/) |

- **Stroke definitions** ([`strokes/`](strokes/)) are traced from fonts under the SIL Open Font License, and keep the fonts' copyright lines and licence.
- **Training pictures** come from the stroke definitions, and from every font's glyphs thinned to their centre lines and redrawn with the board's pen. Those traces are made when the pictures are, and never committed.
- **Where marks go on letters** is read from the OpenType tables of Constructium, Alco Sans and Alcarin Tengwar when the pictures are made, and never committed.
- **Glyph outlines in the demo.** The SIL Open Font License allows them if they ship with the font's copyright line and licence, so they come only from fonts under it. The GPL fonts' exception covers documents that embed the font, which a data file inside a program may not be, so they're for training images only.
- **Fonts left out.** The other Tolkien fonts checked have no clear licence, or forbid changes or redistribution: Tengwar Annatar, Eldamar, Parmaite and Artano, Dan Smith's fonts (including Cirth Erebor), Code2000 and Everson Mono.
- **Python tools** that make the data, installed by uv: [Pillow](https://python-pillow.github.io/) (MIT-CMU licence) draws the glyphs and pictures, [fontTools](https://github.com/fonttools/fonttools) (MIT) reads the fonts, [scikit-image](https://scikit-image.org/) (BSD 3-clause) thins glyphs to their centre lines, [NumPy](https://numpy.org/) and [SciPy](https://scipy.org/) (BSD 3-clause) do the arithmetic, and [PyTorch](https://pytorch.org/) (BSD 3-clause) trains the networks.
- **Glaemscribe** ([BenTalagan/glaemscribe](https://github.com/BenTalagan/glaemscribe)) is under the GNU AGPL 3 or later. Step 1 read its mode files to check the Tengwar marks. Later steps may run it to make test words, but none of it goes into the demo.

## Licence

The code is under the [MIT License](LICENSE). The stroke definitions in [`strokes/`](strokes/) are traced from fonts, and keep the fonts' licence, the SIL Open Font License ([`strokes/OFL.txt`](strokes/OFL.txt)).
