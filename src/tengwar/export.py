"""The networks' weights as the demo will read them (step 3, box 3).

Each weight matrix and bias is stored as 16-bit integers with one scale, so a weight is its integer × the
scale: the integers little-endian, in base64, as in Judging the Journey. Training writes a network's file
to data/model/<script>.json, which git ignores:

    {"script": "runes", "heads": {"shape": ["certh_01", ...]}, "layers": {"conv1.weight": {...}, ...}}

where each layer is {shape, scale, values}, and the layers are named as in PyTorch (network.py).

The demo runs the copies in demo/public/model/, which are committed. `uv run python -m tengwar.export`
copies both networks there from data/model/, and checks they fit the budget. The demo's JavaScript forward
pass is checked against PyTorch on those copies (tests/test_forward.py writes the fixture).
"""

import base64
import json
import shutil

import numpy as np

from . import paths

LEVELS = 32767  # the largest 16-bit integer
BUDGET = 600_000  # bytes, for both networks' weights together (see "Speed and size" in docs/plan.md)


def encode(values):
    """An array as 16-bit integers with one scale: {shape, scale, values}, the values in base64."""
    values = np.asarray(values, dtype=float)
    scale = float(np.abs(values).max()) / LEVELS or 1.0
    ints = np.round(values / scale).astype("<i2")
    return {"shape": list(values.shape), "scale": scale, "values": base64.b64encode(ints.tobytes()).decode()}


def decode(encoded):
    """The array `encode` stored, as the demo reads it."""
    ints = np.frombuffer(base64.b64decode(encoded["values"]), dtype="<i2")
    return (ints * encoded["scale"]).reshape(encoded["shape"])


def exported(script, heads, weights):
    """A network as its file holds it. `weights` is network.weights's {name: array}."""
    return {"script": script, "heads": heads, "layers": {name: encode(v) for name, v in weights.items()}}


def layers(exported_):
    """The exported network's weights, decoded: {name: array}."""
    return {name: decode(encoded) for name, encoded in exported_["layers"].items()}


def path(script):
    return paths.MODELS / f"{script}.json"


def write(exported_):
    """Writes a network's file, and returns its size in bytes."""
    target = path(exported_["script"])
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(exported_, separators=(",", ":")), encoding="utf-8", newline="\n")
    return target.stat().st_size


def read(script):
    return json.loads(path(script).read_text(encoding="utf-8"))


def demo_path(script):
    return paths.DEMO_MODELS / f"{script}.json"


def to_demo(scripts=("runes", "tengwar")):
    """Copies the networks in data/model/ into the demo, and returns their sizes in bytes."""
    sizes = {script: path(script).stat().st_size for script in scripts}
    if sum(sizes.values()) > BUDGET:
        raise ValueError(f"the networks take {sum(sizes.values()):,} bytes, over the budget of {BUDGET:,}")
    paths.DEMO_MODELS.mkdir(parents=True, exist_ok=True)
    for script in scripts:
        shutil.copyfile(path(script), demo_path(script))
    return sizes


if __name__ == "__main__":
    for script, size in to_demo().items():
        print(
            f"Copied {path(script).relative_to(paths.ROOT)} to {demo_path(script).relative_to(paths.ROOT)}: "
            f"{size:,} bytes"
        )
