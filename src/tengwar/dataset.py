"""Training pictures (step 3): many labelled pictures of every class, made by the generator (generate.py) in
parallel and kept in data/pictures/, which git ignores.

`pictures(script, split)` returns a split's pictures, and makes them if they aren't there yet, or if they
were made by other code, settings or data. Each split has its own random seeds, so the validation pictures
are new drawings, though from the same fonts and stroke definitions as the training pictures: they measure
how well a network reads the generator's pictures, not handwriting, which step 4 measures.

A picture's random numbers are seeded by its split, its class and its chunk of CHUNK pictures, so the same
pictures come out however many processes make them.

A Tengwar picture is a letter carrying random marks, placed in code (generate.sample_marked), with each
position carrying a mark as often as MARK_MIX says. Its label is the letter and the mark in each of the five
positions, or NONE: a mark left out of the picture for lack of room is NONE too. The drawing is also made a
little taller or shorter, and raised or lowered, as a hand misses the guide lines (warp.off_lines, step 4).
"""

import hashlib
import multiprocessing
import os
import time
from dataclasses import dataclass

import numpy as np

from . import generate, paths, reference

# Pictures per class in each split: for the Tengwar network, per letter. A Tengwar picture also carries
# marks, which its five other heads learn, so it has more of them, as many in all as the rune network.
COUNTS = {
    "runes": {"train": 2000, "validation": 200},
    "tengwar": {"train": 3000, "validation": 300},
}
CHUNK = 100  # pictures made together, from one seed

# The files whose contents decide the pictures: if any of them changes, the pictures are made again. The
# fonts are checked against their hashes when they are downloaded (fonts.py).
SOURCE = paths.ROOT / "src" / "tengwar"
MODULES = ["dataset", "fonts", "generate", "guides", "marks", "reference", "render", "strokes", "trace"]
INPUTS = [
    *(SOURCE / f"{name}.py" for name in [*MODULES, "vary", "warp"]),
    *sorted(paths.STROKES.glob("*.json")),
    *sorted(paths.REFERENCE.glob("*.csv")),
    paths.REFERENCE / "guide_lines.json",
]


# How often each position carries a mark in a Tengwar training picture (step 3). Above, the commonest
# position, carries one half the time, so the network can't score well there by always answering "none",
# and each of its ten marks is on 5% of the pictures. The other positions carry one less often, so that
# about one picture in five is a bare letter, as visitors will often draw on the Glyph tab. Since the hook
# above was removed (Mark, 2026-12-03), with the other chances kept, about one in four is. random_marks keeps
# step 2's rules: the s-hook goes only on the letters that carry it, and never with a mark below.
MARK_MIX = {
    "above": 0.5,
    "bar_above": 0.15,
    "bar_below": 0.15,
    "below": 0.2,
    "hook": 0.2,
}
NONE = "none"  # the first class of each mark position's head: no mark there

# The head whose classes the pictures are made for, each COUNTS times.
DRAWN = {"runes": "shape", "tengwar": "letter"}


def heads(script):
    """{head: its classes, in the order of the network's outputs}. The rune network has one head, every
    shape in reference/runes.csv. The Tengwar network has a head for the letter and one for each of the five
    mark positions, in reference/tengwar_marks.csv's order, whose first class is NONE."""
    if script == "runes":
        return {"shape": [row["class"] for row in reference.runes()]}
    if script == "tengwar":
        result = {"letter": [row["class"] for row in reference.tengwar_letters()]}
        for row in reference.tengwar_marks():
            result.setdefault(row["position"], [NONE]).append(row["class"])
        return result
    raise ValueError(f"no network for {script!r}")


@dataclass
class Pictures:
    images: np.ndarray  # (n, 48, 48) uint8, ink 255 and paper 0
    labels: dict  # {head: (n,) int16}, each an index into heads(script)[head]
    fonts: np.ndarray  # (n,) int8, an index into `font_names`: its source's font (its letter's, for Tengwar)
    font_names: list

    def __len__(self):
        return len(self.images)

    def where(self, keep):
        """The pictures where `keep`, a boolean array, is true."""
        return Pictures(
            self.images[keep],
            {head: labels[keep] for head, labels in self.labels.items()},
            self.fonts[keep],
            self.font_names,
        )


def font_of(source):
    """The font a source was traced from: its label without "(definition)"."""
    return source.label.split(" (")[0]


def tasks(script, split, per_class):
    """The chunks a split is made in: (script, split, class, chunk, pictures), in the pictures' order."""
    result = []
    for name in heads(script)[DRAWN[script]]:
        for chunk in range(0, per_class, CHUNK):
            result.append((script, split, name, chunk // CHUNK, min(CHUNK, per_class - chunk)))
    return result


def make_chunk(task):
    """One chunk's pictures: (images, [{head: label}, ...], [font, ...])."""
    script, split, name, chunk, count = task
    rng = generate.random(split, name, chunk)
    index = {head: {n: i for i, n in enumerate(names)} for head, names in heads(script).items()}
    images, labels, fonts = [], [], []
    for _ in range(count):
        if script == "runes":
            picture, source = generate.sample(script, name, rng)
            label = {"shape": index["shape"][name]}
        else:
            chosen = generate.random_marks(name, rng, MARK_MIX)
            picture, used = generate.sample_marked(name, chosen, rng, off_lines=True)
            source = used["letter"]
            label = {"letter": index["letter"][name]}
            for position in index:
                if position != "letter":
                    label[position] = index[position][chosen[position] if position in used else NONE]
        images.append(np.round(picture * 255).astype(np.uint8))
        labels.append(label)
        fonts.append(font_of(source))
    return np.stack(images), labels, fonts


def run(tasks_, workers):
    """Each task's chunk, in order, made by `workers` processes, or in this one if `workers` is 0."""
    if workers == 0:
        yield from map(make_chunk, tasks_)
        return
    with multiprocessing.get_context("spawn").Pool(workers) as pool:
        yield from pool.imap(make_chunk, tasks_)


def default_workers():
    """Half the machine's threads, which leaves it usable while the pictures are made."""
    return max(1, (os.cpu_count() or 2) // 2)


def make(script, split, per_class, workers=None, log=print):
    workers = default_workers() if workers is None else workers
    tasks_ = tasks(script, split, per_class)
    images, labels, fonts = [], [], []
    start, step = time.perf_counter(), max(1, len(tasks_) // 10)
    for i, (chunk_images, chunk_labels, chunk_fonts) in enumerate(run(tasks_, workers)):
        images.append(chunk_images)
        labels += chunk_labels
        fonts += chunk_fonts
        if (i + 1) % step == 0 or i + 1 == len(tasks_):
            done = sum(len(c) for c in images)
            log(f"  {script} {split}: {done:,} pictures, {time.perf_counter() - start:.0f}s")
    font_names = sorted(set(fonts))
    return Pictures(
        images=np.concatenate(images),
        labels={head: np.array([row[head] for row in labels], dtype=np.int16) for head in heads(script)},
        fonts=np.array([font_names.index(f) for f in fonts], dtype=np.int8),
        font_names=font_names,
    )


def fingerprint(script, split, per_class):
    digest = hashlib.sha256(f"{script} {split} {per_class} {CHUNK} {generate.SEED}".encode())
    for path in INPUTS:
        digest.update(path.read_bytes().replace(b"\r\n", b"\n"))
    return digest.hexdigest()


def pictures(script, split, per_class=None, workers=None, fresh=False, log=print):
    """A split's pictures, from data/pictures/ if they were made by the same code, settings and data, and
    otherwise made now and kept there."""
    per_class = per_class or COUNTS[script][split]
    path = paths.PICTURES / f"{script}-{split}.npz"
    key = fingerprint(script, split, per_class)
    if path.exists() and not fresh:
        with np.load(path) as data:
            if str(data["key"]) == key:
                return Pictures(
                    data["images"],
                    {head: data[f"label_{head}"] for head in heads(script)},
                    data["fonts"],
                    [str(f) for f in data["font_names"]],
                )
    log(f"Making the {script} {split} pictures, {per_class:,} per class")
    result = make(script, split, per_class, workers, log)
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        path,
        key=key,
        images=result.images,
        fonts=result.fonts,
        font_names=np.array(result.font_names),
        **{f"label_{head}": labels for head, labels in result.labels.items()},
    )
    return result
