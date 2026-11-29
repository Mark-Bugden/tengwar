# Reading the Runes

One browser demo that recognises hand-drawn Tengwar and both kinds of Tolkien's runes, and shows each predicted glyph with its English equivalent.

The title and the slug, `tengwar`, are both open questions in the plan.

**Status:** set up, as of November 2026. The demo is a stub, and nothing is trained yet. The plan, the decisions so far and the milestones are in [docs/plan.md](docs/plan.md), which records how far the build has got.

## Repository layout

| Path | What it is |
| --- | --- |
| [`demo/`](demo/) | The interactive demo for [mark-bugden.com](https://mark-bugden.com/), built with [demo-kit](https://github.com/Mark-Bugden/demo-kit). Its README explains how to run and build it. |
| [`reference/`](reference/) | The hand-checked tables from step 1: the shapes each network learns, and the reading tables for The Hobbit's runes and the Erebor Cirth. Its README gives the sources. |
| [`src/tengwar/`](src/tengwar/) | Python: so far, a loader for `reference/`. The glyph generator, and the networks' training and export, come from step 2 of the plan. |
| [`tests/`](tests/) | Python tests. |
| [`docs/`](docs/) | The plan, and notes on the Tengwar modes for step 8. |

## Running the tests

The Python side uses [uv](https://docs.astral.sh/uv/):

```sh
uv sync
uv run pytest
```

## Fonts and tools

Every font and tool used to make the training data or the demo's glyph outlines goes here, with its licence and where to get it. No font is committed, and nothing is made from one yet.

Step 1 used these fonts only to draw shapes side by side, to check the tables in [`reference/`](reference/). They're the candidates for step 2. Every one allows redistribution.

| Font | Scripts | Licence | Where |
| --- | --- | --- | --- |
| Noto Sans Runic | Runes | SIL Open Font License 1.1 | [notofonts/runic](https://github.com/notofonts/runic) |
| BabelStone Runic | Runes | SIL Open Font License 1.1; "BabelStone" is a Reserved Font Name | [babelstone.co.uk](https://babelstone.co.uk/Fonts/Runic.html) |
| Constructium | Tengwar, Cirth | SIL Open Font License 1.1 | [kreativekorp/open-relay](https://github.com/kreativekorp/open-relay) |
| Alco Sans | Runes, Tengwar, Cirth | SIL Open Font License 1.1 | [kreativekorp/open-relay](https://github.com/kreativekorp/open-relay) |
| Alcarin Tengwar | Tengwar | SIL Open Font License 1.1; "Alcarin" is a Reserved Font Name | [Tosche/Alcarin-Tengwar](https://github.com/Tosche/Alcarin-Tengwar) |
| Tengwar Formal CSUR | Tengwar | SIL Open Font License 1.1; "Tengwar Formal" is a Reserved Font Name | [Free Tengwar Font Project](https://sourceforge.net/projects/freetengwar/files/TengwarFont/) |
| Tengwar Telcontar | Tengwar | GPL 3 or later, with a font exception | [Free Tengwar Font Project](https://sourceforge.net/projects/freetengwar/files/TengwarFont/) |
| FreeMonoTengwar | Tengwar | GPL 3 or later, with a font exception | [Free Tengwar Font Project](https://sourceforge.net/projects/freetengwar/files/TengwarFont/) |

- **Glyph outlines in the demo.** The SIL Open Font License allows them if they ship with the font's copyright line and licence, so they come only from fonts under it. The GPL fonts' exception covers documents that embed the font, which a data file inside a program may not be, so they're for training images only.
- **Fonts left out.** The other Tolkien fonts checked have no clear licence, or forbid changes or redistribution: Tengwar Annatar, Eldamar, Parmaite and Artano, Dan Smith's fonts (including Cirth Erebor), Code2000 and Everson Mono.
- **Glaemscribe** ([BenTalagan/glaemscribe](https://github.com/BenTalagan/glaemscribe)) is under the GNU AGPL 3 or later. Step 1 read its mode files to check the Tengwar marks. Later steps may run it to make test words, but none of it goes into the demo.

## Licence

The code is under the [MIT License](LICENSE).
