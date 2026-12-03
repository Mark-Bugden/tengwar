"""How well the networks keep look-alike classes apart (step 4, last box): the cirth that are mirror images
of each other, and the Tengwar letters that differ mainly in how far a stem reaches. More varied training
pictures can blur them, so after a retraining, each network kept in data/model/ is scored on each set of
validation pictures kept in data/pictures/, the new and the old, and the mistakes within these pairs counted.

    uv run python -m tengwar.lookalikes

It writes the counts into data/model/lookalikes.json, which git ignores. The validation pictures of the
networks trained before 2026-12-03 are kept as data/pictures/<script>-validation-medium.npz, since the new
ones replace them under their own name.
"""

import json
import re

import numpy as np

from . import dataset, export, forward, measure, paths, reference

# Tengwar letters that differ mainly in how far a stem reaches (see "Stroke variation" in docs/plan.md).
HEIGHT_PAIRS = [("short_carrier", "long_carrier"), ("yanta", "hyarmen"), ("ore", "thule"), ("vala", "formen")]


def mirror_pairs():
    """The cirth that are mirror images of each other, from reference/runes.csv: [(class, mirror image)]."""
    pairs = []
    for row in reference.runes():
        found = re.match(r"mirror image of (\d+)(a?)", row["shape"])
        if found:
            pairs.append((row["class"], f"certh_{int(found[1]):02d}{found[2]}"))
    return pairs


def pairs(script):
    return mirror_pairs() if script == "runes" else HEIGHT_PAIRS


def mixed_up(truth, predicted, names, pairs_):
    """For each pair, how many pictures of either class are read as the other: {"a / b": count}."""
    index = {name: i for i, name in enumerate(names)}
    result = {}
    for a, b in pairs_:
        i, j = index[a], index[b]
        either_way = ((truth == i) & (predicted == j)) | ((truth == j) & (predicted == i))
        result[f"{a} / {b}"] = int(either_way.sum())
    return result


def validation_sets(script):
    """The validation pictures kept for a script: {name: path}, the current set first."""
    found = sorted(paths.PICTURES.glob(f"{script}-validation*.npz"))
    return {path.stem: path for path in sorted(found, key=lambda path: path.stem != f"{script}-validation")}


def scored(name, script, path):
    """One network on one set of validation pictures: the accuracy of the head the pictures are drawn for, and
    the mix-ups within each pair."""
    exported = export.read(name)
    head = dataset.DRAWN[script]
    names = exported["heads"][head]
    with np.load(path) as data:
        images, truth = data["images"], data[f"label_{head}"].astype(int)
    predicted = forward.logits(export.layers(exported), images.astype(np.float64) / 255)[head].argmax(axis=1)
    within = mixed_up(truth, predicted, names, pairs(script))
    in_pairs = np.isin(truth, [names.index(c) for pair in pairs(script) for c in pair])
    return {
        "accuracy": float((truth == predicted).mean()),
        "pictures": len(truth),
        "pair_pictures": int(in_pairs.sum()),
        "mixed_up": sum(within.values()),
        "pairs": within,
    }


def main():
    result = {}
    for name, script in measure.NETWORKS.items():
        if not export.path(name).exists():
            continue
        for pictures, path in validation_sets(script).items():
            part = scored(name, script, path)
            result[f"{name} on {pictures}"] = part
            print(
                f"{name} on {pictures}: {part['accuracy']:.2%} of {part['pictures']:,} read right; within the"
                f" pairs, {part['mixed_up']} of {part['pair_pictures']:,} read as the other"
            )
            shown = ", ".join(f"{pair} {count}" for pair, count in part["pairs"].items() if count)
            print(f"  {shown or 'none'}")
    out = paths.MODELS / "lookalikes.json"
    out.write_text(json.dumps(result, indent=1), encoding="utf-8")
    print(f"wrote {out.relative_to(paths.ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
