"""Training a network on the generator's pictures (step 3).

    uv sync --group model
    uv run python -m tengwar.fonts           # once: the fonts the pictures are drawn from
    uv run python -m tengwar.train runes     # makes the pictures, trains, scores and exports

It makes the training and validation pictures (dataset.py), unless data/pictures/ already holds them, and
trains the network (network.py). It writes into data/model/, which git ignores:

- <script>.pt: the network, with its settings and each pass's losses.
- <script>-scores.json: its scores on the validation pictures (`scores`).
- <script>.json: its weights as the demo will read them (export.py). The NumPy forward pass (forward.py) is
  run on them, to check that storing the weights as 16-bit integers keeps the network's answers.

`--workers` and `--threads` set how many processes make the pictures and how many threads train: half the
machine's by default, which leaves it usable.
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
    return float((truth == predicted).mean()) if len(truth) else float("nan")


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
    doesn't use removed before the softmax."""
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
    return result


def report(result, log=print):
    for name, part in result.items():
        log(f"{name}: {part['accuracy']:.2%} of {part['pictures']:,} validation pictures")
        if "worst" in part:
            log("  worst classes: " + ", ".join(f"{c} {a:.0%}" for c, a in part["worst"]))
            log("  by font: " + ", ".join(f"{f} {a:.1%}" for f, a in part["by_font"].items()))
        log(
            "  commonest confusions: " + ", ".join(f"{t} read as {p} ({n})" for t, p, n in part["confusions"])
        )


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
    parser.add_argument("script", choices=["runes"])
    parser.add_argument("--workers", type=int, default=None, help="processes making the pictures")
    parser.add_argument("--threads", type=int, default=None, help="threads training the network")
    parser.add_argument("--fresh", action="store_true", help="make the pictures again even if they're kept")
    args = parser.parse_args(argv)

    import torch  # in the optional `model` group

    from . import network

    torch.set_num_threads(args.threads or dataset.default_workers())
    heads = dataset.heads(args.script)
    training = dataset.pictures(args.script, "train", workers=args.workers, fresh=args.fresh)
    validation = dataset.pictures(args.script, "validation", workers=args.workers, fresh=args.fresh)
    print(f"{len(training):,} training and {len(validation):,} validation pictures")

    start = time.perf_counter()
    trained, history = network.train(training, validation, heads)
    minutes = (time.perf_counter() - start) / 60
    weights = network.weights(trained)
    print(f"Trained in {minutes:.1f} minutes: {sum(v.size for v in weights.values()):,} weights")

    paths.MODELS.mkdir(parents=True, exist_ok=True)
    torch.save(
        {"state": trained.state_dict(), "heads": heads, "settings": network.settings(), "history": history},
        paths.MODELS / f"{args.script}.pt",
    )
    logits = network.logits(trained, validation.images)
    result = scores(args.script, heads, logits, validation)
    report(result)

    exported_ = export.exported(args.script, heads, weights)
    size = export.write(exported_)
    print(f"Exported {export.path(args.script).relative_to(paths.ROOT)}: {size / 1000:.0f} KB")
    checked = check_export(exported_, logits, validation)
    for head, part in checked.items():
        print(
            f"  16-bit weights, {head}: top answer changed on {part['changed']:.3%} of the validation "
            f"pictures; largest change in a probability {part['largest_difference']:.5f}"
        )
    summary = {
        "minutes": minutes,
        "passes": len(history),
        "weights": sum(v.size for v in weights.values()),
        "export_bytes": size,
        "export_check": checked,
        "scores": result,
        "history": history,
        "settings": network.settings(),
        "pictures": {"train": len(training), "validation": len(validation)},
    }
    target = paths.MODELS / f"{args.script}-scores.json"
    target.write_text(json.dumps(summary, indent=1), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
