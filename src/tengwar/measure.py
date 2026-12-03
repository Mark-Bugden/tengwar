"""Scoring the networks on Mark's hand-drawn test set (step 4, box 5): how far his handwriting is from the
generator's pictures.

    uv run python -m tengwar.measure
    uv run python -m tengwar.measure --fit-from 0.45

Each drawing in drawings/test/ becomes the network's picture as the demo will make it (preprocess.py), and is
read by the exported network (export.py) with the NumPy forward pass that the demo's JavaScript copies
(forward.py). The test set is only ever scored: the networks never train on it.

The scores are those train.py gives the generator's validation pictures, with a 95% interval, since the test
set is small. For a mark position, it also gives the share of the drawings carrying a mark there that are read
right, since most drawings carry none. It writes, into data/, which git ignores:

- model/<network>-drawings.json: the scores, and every drawing read wrong.
- samples/<network>-drawings-wrong.png: the pictures of the drawings read wrong, for checking by eye.

`--fit-from` fits runes to the lines from another height than reference/guide_lines.json's, to try it.
"""

import argparse
import json
import math

import numpy as np

from . import collect, dataset, export, forward, paths, preprocess, sheets, train

# The exported networks scored, and the drawings each reads: the networks the demo will use, and for
# comparison, those trained on the medium amount of variation before step 4's last box, and the Tengwar
# network trained on the lines in step 3. Those that aren't in data/model/ are passed over.
NETWORKS = {
    "runes": "runes",
    "tengwar": "tengwar",
    "runes-medium": "runes",
    "tengwar-medium": "tengwar",
    "tengwar-on-lines": "tengwar",
}
Z = 1.96  # for a 95% interval


def interval(accuracy, count):
    """The 95% Wilson interval of an accuracy measured on `count` drawings, as (low, high)."""
    if not count:
        return (float("nan"), float("nan"))
    middle = (accuracy + Z**2 / (2 * count)) / (1 + Z**2 / count)
    half = Z * math.sqrt(accuracy * (1 - accuracy) / count + Z**2 / (4 * count**2)) / (1 + Z**2 / count)
    return (middle - half, middle + half)


def labels(drawings, heads):
    """{head: (n,) class indices} for the drawings, as dataset.py labels its pictures: a Tengwar position with
    no mark is dataset.NONE, as is a position an older network has and the drawings don't, the hook above."""
    result = {}
    for head, names in heads.items():
        index = {name: i for i, name in enumerate(names)}
        if head == "shape":
            result[head] = np.array([index[d["label"]] for d in drawings])
        elif head == "letter":
            result[head] = np.array([index[d["label"]["letter"]] for d in drawings])
        else:
            result[head] = np.array([index[d["label"].get(head) or dataset.NONE] for d in drawings])
    return result


def scored(accuracy, count):
    return {"accuracy": accuracy, "drawings": count, "interval": interval(accuracy, count)}


def scores(script, heads, logits, truth):
    """For each head, the accuracy with its interval, the classes read wrong most often, and the commonest
    confusions. For a mark position, also the accuracy on the drawings carrying a mark there, and how many
    without one were read as having one. For the rune network, the same within each rune system, as train.py
    scores them. For the Tengwar network, the share read wholly right, the letter and every position in the
    class list, and the letter on bare drawings and marked ones. A network trained before Mark removed the
    hook above (2026-12-03) still has a head for it, which is scored like the others but left out of the
    whole, so that older and newer networks are judged alike."""
    result = {}
    for head, names in heads.items():
        t, p = truth[head], logits[head].argmax(axis=1)
        wrong = {names[c]: int((p[t == c] != c).sum()) for c in np.unique(t)}
        result[head] = {
            **scored(train.accuracy_of(t, p), len(t)),
            "most_wrong": sorted(((n, k) for n, k in wrong.items() if k), key=lambda item: -item[1])[:12],
            "confusions": train.confusions(t, p, names),
        }
        if head not in ("shape", "letter"):
            carried = t != 0
            result[head]["carried"] = scored(train.accuracy_of(t[carried], p[carried]), int(carried.sum()))
            result[head]["seen_where_none"] = int(((t == 0) & (p != 0)).sum())
    if script == "runes":
        names = heads["shape"]
        t = truth["shape"]
        for system, table in train.SYSTEMS.items():
            keep = [names.index(row["class"]) for row in table()]
            mine = np.isin(t, keep)
            p = train.masked(logits["shape"][mine], keep)
            result[system] = {
                **scored(train.accuracy_of(t[mine], p), int(mine.sum())),
                "classes": len(keep),
                "confusions": train.confusions(t[mine], p, names),
            }
    if script == "tengwar":
        right = {h: logits[h].argmax(axis=1) == truth[h] for h in heads if h in dataset.heads(script)}
        whole = np.all(list(right.values()), axis=0)
        result["whole"] = scored(train.share(whole), len(whole))
        marked = np.any([truth[h] != 0 for h in heads if h != "letter"], axis=0)
        result["letter"]["bare"] = scored(train.share(right["letter"][~marked]), int((~marked).sum()))
        result["letter"]["marked"] = scored(train.share(right["letter"][marked]), int(marked.sum()))
    return result


def read_wrong(drawings, heads, logits, truth):
    """Every drawing read wrong: its prompt, and for each head read wrong, what it is and what was read."""
    result = []
    for i, drawing in enumerate(drawings):
        wrong = {
            head: [names[truth[head][i]], names[int(logits[head][i].argmax())]]
            for head, names in heads.items()
            if logits[head][i].argmax() != truth[head][i]
        }
        if wrong:
            result.append({"prompt": drawing["prompt"], "wrong": wrong})
    return result


def percent(part):
    low, high = part["interval"]
    return f"{part['accuracy']:.1%} of {part['drawings']} ({low:.1%} to {high:.1%})"


def report(name, result, synthetic=None, log=print):
    log(f"== {name}")
    for head, part in result.items():
        if not isinstance(part, dict) or "accuracy" not in part:
            continue
        seen = ""
        if synthetic and head in synthetic:
            seen = f", against {synthetic[head]['accuracy']:.2%} of the validation pictures"
        log(f"{head}: {percent(part)}{seen}")
        for key in ("bare", "marked", "carried"):
            if key in part:
                log(f"  {key}: {percent(part[key])}")
        if part.get("seen_where_none"):
            log(f"  read as a mark where there is none: {part['seen_where_none']}")
        if part.get("most_wrong"):
            log("  read wrong most: " + ", ".join(f"{n} {k}" for n, k in part["most_wrong"]))
        if part.get("confusions"):
            log("  confusions: " + ", ".join(f"{t} as {p} ({n})" for t, p, n in part["confusions"]))


def wrong_sheet(script, pictures, drawings, wrong):
    """The pictures of the drawings read wrong, each captioned with what it is and what was read."""
    by_prompt = {d["prompt"]: i for i, d in enumerate(drawings)}
    cells = []
    for item in wrong:
        caption = f"{item['prompt']}: " + "; ".join(f"{t} as {p}" for t, p in item["wrong"].values())
        cells.append(sheets.sample_cell(pictures[by_prompt[item["prompt"]]], script, caption, lines=3))
    return sheets.grid(cells, 6) if cells else None


def measure(name, script, fit_from=preprocess.FIT_FROM, log=print):
    """Scores one exported network on the test set, writes its scores and sheet, and returns the scores."""
    exported = export.read(name)
    heads = exported["heads"]
    drawings = collect.drawings("test", script)
    pictures = np.stack([preprocess.picture(d["strokes"], script, fit_from) for d in drawings])
    logits = forward.logits(export.layers(exported), pictures)
    truth = labels(drawings, heads)
    result = scores(script, heads, logits, truth)
    result["wrong"] = read_wrong(drawings, heads, logits, truth)
    result["fit_from"] = fit_from
    synthetic_path = paths.MODELS / f"{name}-scores.json"
    synthetic = None
    if synthetic_path.exists():
        synthetic = json.loads(synthetic_path.read_text(encoding="utf-8"))["scores"]
    report(name, result, synthetic, log)
    suffix = "" if fit_from == preprocess.FIT_FROM else f"-fit-{fit_from}"
    out = paths.MODELS / f"{name}-drawings{suffix}.json"
    out.write_text(json.dumps(result, indent=1), encoding="utf-8")
    sheet = wrong_sheet(script, pictures, drawings, result["wrong"])
    if sheet:
        paths.SAMPLES.mkdir(parents=True, exist_ok=True)
        sheet.save(paths.SAMPLES / f"{name}-drawings-wrong{suffix}.png")
    log(f"wrote {out.relative_to(paths.ROOT)}")
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--fit-from", type=float, default=preprocess.FIT_FROM)
    args = parser.parse_args(argv)
    for name, script in NETWORKS.items():
        if export.path(name).exists():
            measure(name, script, args.fit_from)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
