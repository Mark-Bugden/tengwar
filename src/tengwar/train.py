"""Training a network on the generator's pictures (step 3).

    uv sync --group model
    uv run python -m tengwar.fonts           # once: the fonts the pictures are drawn from
    uv run python -m tengwar.train runes     # makes the pictures, trains, scores and exports
    uv run python -m tengwar.train tengwar

It makes the training and validation pictures (dataset.py), unless data/pictures/ already holds them, and
trains the network (network.py). It writes into data/model/, which git ignores:

- <script>.pt: the network, with its settings and each pass's losses.
- <script>-scores.json: its scores on the validation pictures (`scores`).
- <script>.json: its weights as the demo will read them (export.py). The NumPy forward pass (forward.py) is
  run on them, to check that storing the weights as 16-bit integers keeps the network's answers.

`--workers` and `--threads` set how many processes make the pictures and how many threads train: half the
machine's by default, which leaves it usable.

`--hold-out FONT` checks how well the network reads a font it has never seen, as handwriting will be: it
trains without the pictures drawn from that font, stops on the other fonts' validation pictures, and scores
the network on that font's. A Tengwar picture counts as its letter's font, so the held-out font's marks can
still be on other fonts' letters. It writes <script>-without-<font>.pt and -scores.json, and no export.
"""

import argparse
import json
import time

import numpy as np

from . import dataset, export, forward, paths, reference

# For the rune network, the classes each rune system uses: shapes outside the selected system are removed
# before the softmax (see "Networks" in docs/plan.md).
SYSTEMS = {"hobbit": reference.hobbit, "erebor": reference.erebor}
SHOWN = 12  # the worst classes and the commonest confusions listed


def accuracy_of(truth, predicted):
    return share(truth == predicted)


def share(flags):
    """The share of true values."""
    return float(np.mean(flags)) if len(flags) else float("nan")


def confusions(truth, predicted, names, count=SHOWN):
    """The commonest mistakes: [(true class, predicted class, how often), ...]."""
    wrong = truth != predicted
    pairs, counts = np.unique(np.stack([truth[wrong], predicted[wrong]]), axis=1, return_counts=True)
    order = np.argsort(-counts, kind="stable")[:count]
    return [(names[pairs[0, i]], names[pairs[1, i]], int(counts[i])) for i in order]


def masked(logits, keep):
    """The predicted class when only the classes in `keep` (indices) are allowed."""
    keep = np.asarray(keep)
    return keep[logits[:, keep].argmax(axis=1)]


def scores(script, heads, logits, pictures):
    """For each head: the accuracy, the worst classes, the commonest confusions, and the accuracy on the
    pictures from each font. For the rune network, the same within each rune system, with the shapes it
    doesn't use removed before the softmax. For the Tengwar network, the share of pictures read wholly
    right, the letter and all six positions, and the letter's accuracy on bare letters and marked ones."""
    result = {}
    for head, names in heads.items():
        truth = pictures.labels[head].astype(int)
        predicted = logits[head].argmax(axis=1)
        per_class = {
            names[c]: accuracy_of(truth[truth == c], predicted[truth == c]) for c in np.unique(truth)
        }
        result[head] = {
            "accuracy": accuracy_of(truth, predicted),
            "pictures": len(truth),
            "worst": sorted(per_class.items(), key=lambda item: item[1])[:SHOWN],
            "confusions": confusions(truth, predicted, names),
            "by_font": {
                font: accuracy_of(truth[pictures.fonts == i], predicted[pictures.fonts == i])
                for i, font in enumerate(pictures.font_names)
            },
        }
    if script == "runes":
        names = heads["shape"]
        truth = pictures.labels["shape"].astype(int)
        for system, table in SYSTEMS.items():
            keep = [names.index(row["class"]) for row in table()]
            mine = np.isin(truth, keep)
            predicted = masked(logits["shape"][mine], keep)
            result[system] = {
                "classes": len(keep),
                "accuracy": accuracy_of(truth[mine], predicted),
                "pictures": int(mine.sum()),
                "confusions": confusions(truth[mine], predicted, names),
            }
    if script == "tengwar":
        right = np.all([logits[h].argmax(axis=1) == pictures.labels[h] for h in heads], axis=0)
        result["whole"] = {"accuracy": share(right), "pictures": len(right)}
        marked = np.any([pictures.labels[h] != 0 for h in heads if h != "letter"], axis=0)
        letter = logits["letter"].argmax(axis=1) == pictures.labels["letter"]
        result["letter"]["bare"] = share(letter[~marked])
        result["letter"]["marked"] = share(letter[marked])
    return result


def report(result, log=print):
    for name, part in result.items():
        log(f"{name}: {part['accuracy']:.2%} of {part['pictures']:,} validation pictures")
        if "bare" in part:
            log(f"  bare letters {part['bare']:.2%}, letters with marks {part['marked']:.2%}")
        if "worst" in part:
            log("  worst classes: " + ", ".join(f"{c} {a:.0%}" for c, a in part["worst"]))
            log("  by font: " + ", ".join(f"{f} {a:.1%}" for f, a in part["by_font"].items()))
        if "confusions" in part:
            shown = ", ".join(f"{t} read as {p} ({n})" for t, p, n in part["confusions"])
            log(f"  commonest confusions: {shown}")


def held_out(training, validation, font, drawn):
    """The pictures for training without `font`: the training pictures from the other fonts, the validation
    pictures from the other fonts, to stop on, and the validation pictures from `font`, to score, without
    those of classes it alone draws, which have no training pictures left. `drawn` is the head the pictures
    are made for (dataset.DRAWN)."""
    if font not in training.font_names:
        raise SystemExit(f"no pictures from {font!r}; the fonts are {', '.join(training.font_names)}")
    rest = training.where(training.fonts != training.font_names.index(font))
    mine = validation.fonts == validation.font_names.index(font)
    taught = np.isin(validation.labels[drawn], np.unique(rest.labels[drawn]))
    return rest, validation.where(~mine), validation.where(mine & taught)


def check_export(exported_, network_logits, pictures):
    """How the exported weights' answers differ from PyTorch's: the share of pictures whose top answer
    changes, and the largest change in a probability."""
    ours = forward.logits(export.layers(exported_), pictures.images.astype(np.float64) / 255)
    result = {}
    for head, values in network_logits.items():
        p, q = forward.softmax(values.astype(np.float64)), forward.softmax(ours[head])
        result[head] = {
            "changed": float((p.argmax(axis=1) != q.argmax(axis=1)).mean()),
            "largest_difference": float(np.abs(p - q).max()),
        }
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m tengwar.train", description=__doc__.split("\n")[0])
    parser.add_argument("script", choices=["runes", "tengwar"])
    parser.add_argument("--workers", type=int, default=None, help="processes making the pictures")
    parser.add_argument("--threads", type=int, default=None, help="threads training the network")
    parser.add_argument("--fresh", action="store_true", help="make the pictures again even if they're kept")
    parser.add_argument("--hold-out", metavar="FONT", help="train without this font, and score on it")
    args = parser.parse_args(argv)

    import torch  # in the optional `model` group

    from . import network

    torch.set_num_threads(args.threads or dataset.default_workers())
    heads = dataset.heads(args.script)
    training = dataset.pictures(args.script, "train", workers=args.workers, fresh=args.fresh)
    validation = dataset.pictures(args.script, "validation", workers=args.workers, fresh=args.fresh)
    name, held = args.script, None
    if args.hold_out:
        drawn = dataset.DRAWN[args.script]
        training, validation, held = held_out(training, validation, args.hold_out, drawn)
        name = f"{args.script}-without-{args.hold_out.lower().replace(' ', '-')}"
        classes = len(np.unique(held.labels[drawn]))
        print(f"Holding out {args.hold_out}: {len(held):,} of its validation pictures, of {classes} classes")
    print(f"{len(training):,} training and {len(validation):,} validation pictures")

    start = time.perf_counter()
    trained, history = network.train(training, validation, heads)
    minutes = (time.perf_counter() - start) / 60
    weights = network.weights(trained)
    print(f"Trained in {minutes:.1f} minutes: {sum(v.size for v in weights.values()):,} weights")

    paths.MODELS.mkdir(parents=True, exist_ok=True)
    torch.save(
        {"state": trained.state_dict(), "heads": heads, "settings": network.settings(), "history": history},
        paths.MODELS / f"{name}.pt",
    )
    logits = network.logits(trained, validation.images)
    result = scores(args.script, heads, logits, validation)
    report(result)
    summary = {
        "minutes": minutes,
        "passes": len(history),
        "weights": sum(v.size for v in weights.values()),
        "scores": result,
        "history": history,
        "settings": network.settings(),
        "pictures": {"train": len(training), "validation": len(validation)},
    }
    if held is not None:
        print(f"\nOn {args.hold_out}'s pictures, which it never trained on:")
        summary["held_out"] = scores(args.script, heads, network.logits(trained, held.images), held)
        report(summary["held_out"])
        write_summary(name, summary)
        return

    exported_ = export.exported(args.script, heads, weights)
    size = export.write(exported_)
    print(f"Exported {export.path(args.script).relative_to(paths.ROOT)}: {size / 1000:.0f} KB")
    checked = check_export(exported_, logits, validation)
    for head, part in checked.items():
        print(
            f"  16-bit weights, {head}: top answer changed on {part['changed']:.3%} of the validation "
            f"pictures; largest change in a probability {part['largest_difference']:.5f}"
        )
    write_summary(name, {**summary, "export_bytes": size, "export_check": checked})


def write_summary(name, summary):
    target = paths.MODELS / f"{name}-scores.json"
    target.write_text(json.dumps(summary, indent=1), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
