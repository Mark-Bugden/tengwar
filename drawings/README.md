# Hand-drawn glyphs

Mark's drawings, made on the collection page (step 4 of the [plan](../docs/plan.md)), which saves each one here as soon as he finishes it. The repo's [README](../README.md#drawing-the-hand-drawn-set) says how to run it.

| File | What it holds |
| --- | --- |
| `test/runes.jsonl`, `test/tengwar.jsonl` | The test set: 5 drawings of each rune shape, and 5 of each Tengwar letter, one bare and four with marks, except that hyarmen and upright silme and esse never carry a mark above. The 9 drawings with a hook above, prompts 30, 49, 62, 73, 114, 123, 139, 141 and 212, left the set when Mark removed that mark on 2026-12-03, so it holds 340 runes and 216 Tengwar letters. The networks never train on it, and it is never replayed. |
| `test/prompts.json` | The test set's list of prompts: which glyph each asks for, in the order the page asks for them. It is committed so that it stays the same while Mark draws it, whatever changes in the generator. `uv run python -m tengwar.collect` adds a model to each prompt for the page. |
| `finetune/runes.jsonl`, `finetune/tengwar.jsonl` | The fine-tuning set, whose size is decided after step 4's box 5. |

Each line is one drawing, written in JSON, in the order they were drawn:

| Field | What it is |
| --- | --- |
| `set` | `"test"` or `"finetune"`, as the file's folder says. |
| `network` | `"runes"` or `"tengwar"`, as the file's name says. |
| `prompt` | The number of the prompt drawn, in the set's `prompts.json`. |
| `label` | What was drawn. For a rune, its class, such as `"certh_01"`. For Tengwar, the letter and the mark in each position, `null` where there's none: `{"letter": "tinco", "above": "three_dots", "bar_above": "bar_above", "bar_below": null, "below": null, "hook": null}`. |
| `model` | Which source's version of the glyph the page showed as the model, such as `"Alco Sans"` or `"Constructium (definition)"`. For Tengwar, one for the letter and one for each mark. |
| `strokes` | The strokes in the order drawn, each a list of `[x, y]` points, as the board records them: in the guide lines' units, with `y` up from the baseline in rune or letter-body heights, and `x` from the board's left edge. Rounded to a thousandth. A stroke of one point is a dot. |
| `pointer` | What it was drawn with: `"mouse"`, `"pen"` or `"touch"`. |
| `board` | The board's width and height on screen, in CSS pixels. |
| `drawn` | When it was saved, in UTC. |

In Python, `tengwar.collect.drawings(set, network)` reads one file, and `tengwar.preprocess.picture(strokes, network)` turns a drawing into the network's picture. `tests/test_collect.py` checks every drawing here.
