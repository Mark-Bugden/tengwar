"""The networks' forward pass in plain NumPy, from their exported weights (export.py).

It is the reference for the demo's JavaScript (step 5), and it checks that storing the weights as 16-bit
integers keeps the network's answers. It follows network.py step by step: valid 3×3 convolutions, ReLU, 2×2
max pooling that drops an odd last row and column, then the dense layers, flattened in the order (filter,
row, column).
"""

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view


def convolve(x, weight, bias):
    """(n, channels, h, w) through (filters, channels, 3, 3) filters: (n, filters, h − 2, w − 2)."""
    windows = sliding_window_view(x, (3, 3), axis=(2, 3))
    return np.einsum("nchwij,fcij->nfhw", windows, weight, optimize=True) + bias[None, :, None, None]


def pool(x):
    """2×2 max pooling, dropping an odd last row and column."""
    n, c, h, w = x.shape
    return x[:, :, : h // 2 * 2, : w // 2 * 2].reshape(n, c, h // 2, 2, w // 2, 2).max(axis=(3, 5))


def softmax(x):
    e = np.exp(x - x.max(axis=1, keepdims=True))
    return e / e.sum(axis=1, keepdims=True)


def run(layers, pictures):
    """The network on (n, 48, 48) pictures, ink 1 and paper 0. `layers` is export.layers's {name: array}.

    Returns the feature maps, (n, 8, 46, 46) and (n, 16, 21, 21) after ReLU, and {head: (n, classes)
    logits}.
    """
    x = np.asarray(pictures, dtype=np.float64)[:, None]
    first = np.maximum(convolve(x, layers["conv1.weight"], layers["conv1.bias"]), 0)
    second = np.maximum(convolve(pool(first), layers["conv2.weight"], layers["conv2.bias"]), 0)
    flat = pool(second).reshape(len(x), -1)
    hidden = np.maximum(flat @ layers["hidden.weight"].T + layers["hidden.bias"], 0)
    heads = sorted({name.split(".")[1] for name in layers if name.startswith("heads.")})
    logits = {
        head: hidden @ layers[f"heads.{head}.weight"].T + layers[f"heads.{head}.bias"] for head in heads
    }
    return (first, second), logits


def logits(layers, pictures, batch=500):
    """Only the logits, in batches, for many pictures."""
    parts = [run(layers, pictures[start : start + batch])[1] for start in range(0, len(pictures), batch)]
    return {head: np.concatenate([p[head] for p in parts]) for head in parts[0]}
