"""The networks (step 3), in PyTorch, which is in the optional `model` dependency group:
`uv sync --group model`.

The rune network and the Tengwar network are the same small CNN up to their outputs (see "Networks" in
docs/plan.md):

1. The 48×48 picture, ink 1 and paper 0.
2. 8 filters of 3×3, then ReLU: 8 maps of 46×46, max-pooled 2×2 to 23×23.
3. 16 filters of 3×3, each reading all 8 pooled maps, then ReLU: 16 maps of 21×21, max-pooled to 10×10,
   which is 1,600 numbers.
4. A layer of 64, with ReLU.
5. One output layer per head, each a softmax over its classes. The rune network has one head, the 68
   shapes.

**Training:** Adam, in batches of BATCH pictures, minimising the cross-entropy summed over the heads. The
rate starts at RATE and is halved when the validation loss hasn't improved for 2 passes over the training
pictures. Training stops when it hasn't improved for PATIENCE passes, or after EPOCHS, and keeps the best
pass.
"""

import copy
import time

import numpy as np
import torch
from torch import nn

FILTERS = (8, 16)
HIDDEN = 64
POOLED = 10  # the side of the second layer's maps after pooling: (48 − 2) / 2 = 23, (23 − 2) / 2 = 10
BATCH, RATE, EPOCHS, PATIENCE = 256, 1e-3, 40, 5
SEED = 20261129
SETTINGS = ["FILTERS", "HIDDEN", "BATCH", "RATE", "EPOCHS", "PATIENCE", "SEED"]


class Network(nn.Module):
    def __init__(self, heads):
        """`heads` is {head: number of classes}."""
        super().__init__()
        self.conv1 = nn.Conv2d(1, FILTERS[0], 3)
        self.conv2 = nn.Conv2d(FILTERS[0], FILTERS[1], 3)
        self.hidden = nn.Linear(FILTERS[1] * POOLED * POOLED, HIDDEN)
        self.heads = nn.ModuleDict({name: nn.Linear(HIDDEN, n) for name, n in heads.items()})

    def maps(self, x):
        """The two layers' feature maps, after ReLU and before pooling, as the demo shows them."""
        first = torch.relu(self.conv1(x))
        second = torch.relu(self.conv2(nn.functional.max_pool2d(first, 2)))
        return first, second

    def forward(self, x):
        """`x` is (n, 48, 48) pictures; returns {head: (n, classes) logits}."""
        _, second = self.maps(x[:, None])
        hidden = torch.relu(self.hidden(nn.functional.max_pool2d(second, 2).flatten(1)))
        return {name: head(hidden) for name, head in self.heads.items()}


def as_input(images):
    """uint8 pictures, ink 255, as the network's input, ink 1."""
    return images.float() / 255


def loss_of(outputs, labels):
    return sum(nn.functional.cross_entropy(outputs[head], labels[head]) for head in outputs)


def logits(network, images, batch=2048):
    """{head: (n, classes) logits} for uint8 pictures, as NumPy arrays."""
    network.eval()
    images = torch.as_tensor(images)
    parts = []
    with torch.no_grad():
        for start in range(0, len(images), batch):
            parts.append(network(as_input(images[start : start + batch])))
    return {head: torch.cat([p[head] for p in parts]).numpy() for head in parts[0]}


def train(training, validation, heads, log=print):
    """A network trained on `training` and stopped on `validation` (dataset.Pictures), with `heads` as
    dataset.heads gives them. Returns the network and each pass's losses and accuracies."""
    torch.manual_seed(SEED)
    network = Network({head: len(names) for head, names in heads.items()})
    images = torch.from_numpy(training.images)
    labels = {head: torch.from_numpy(training.labels[head].astype(np.int64)) for head in heads}
    check = {head: torch.from_numpy(validation.labels[head].astype(np.int64)) for head in heads}
    optimiser = torch.optim.Adam(network.parameters(), lr=RATE)
    scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(optimiser, factor=0.5, patience=2)
    order = torch.Generator().manual_seed(SEED)
    best, best_loss, since, history = None, float("inf"), 0, []
    for epoch in range(1, EPOCHS + 1):
        start = time.perf_counter()
        network.train()
        total = 0.0
        for batch in torch.randperm(len(images), generator=order).split(BATCH):
            loss = loss_of(network(as_input(images[batch])), {head: labels[head][batch] for head in heads})
            optimiser.zero_grad()
            loss.backward()
            optimiser.step()
            total += loss.item() * len(batch)
        out = logits(network, validation.images)
        loss = float(loss_of({head: torch.from_numpy(v) for head, v in out.items()}, check))
        accuracy = {head: float((out[head].argmax(1) == validation.labels[head]).mean()) for head in heads}
        rate = optimiser.param_groups[0]["lr"]
        scheduler.step(loss)
        history.append(
            {
                "epoch": epoch,
                "train_loss": total / len(images),
                "loss": loss,
                "accuracy": accuracy,
                "rate": rate,
            }
        )
        shown = ", ".join(f"{head} {value:.2%}" for head, value in accuracy.items())
        log(
            f"  pass {epoch}: training loss {total / len(images):.4f}, validation loss {loss:.4f}, "
            f"{shown}, {time.perf_counter() - start:.0f}s"
        )
        if loss < best_loss - 1e-4:
            best, best_loss, since = copy.deepcopy(network.state_dict()), loss, 0
        else:
            since += 1
            if since >= PATIENCE:
                break
    network.load_state_dict(best)
    return network, history


def weights(network):
    """The network's weights and biases as NumPy arrays, by PyTorch's names, such as "conv1.weight"."""
    return {name: values.detach().numpy().copy() for name, values in network.state_dict().items()}


def settings():
    return {name: globals()[name] for name in SETTINGS}
