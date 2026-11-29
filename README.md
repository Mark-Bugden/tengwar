# Reading the Runes

One browser demo that recognises hand-drawn Tengwar and both kinds of Tolkien's runes, and shows each predicted glyph with its English equivalent.

The title and the slug, `tengwar`, are both open questions in the plan.

**Status:** set up, as of November 2026. The demo is a stub, and nothing is trained yet. The plan, the decisions so far and the milestones are in [docs/plan.md](docs/plan.md), which records how far the build has got.

## Repository layout

| Path | What it is |
| --- | --- |
| [`demo/`](demo/) | The interactive demo for [mark-bugden.com](https://mark-bugden.com/), built with [demo-kit](https://github.com/Mark-Bugden/demo-kit). Its README explains how to run and build it. |
| [`src/tengwar/`](src/tengwar/) | Python: the glyph generator, and the networks' training and export, from step 2 of the plan. Empty so far. |
| [`tests/`](tests/) | Python tests. |
| [`docs/`](docs/) | The plan. |

## Running the tests

The Python side uses [uv](https://docs.astral.sh/uv/):

```sh
uv sync
uv run pytest
```

## Fonts and tools

Every font and tool used to make the training data or the demo's glyph outlines goes here, with its licence and where to get it. None is used yet: steps 1 and 2 of the plan choose them.

## Licence

The code is under the [MIT License](LICENSE).
