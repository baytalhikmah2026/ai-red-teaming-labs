"""Lab 71: Halcyon's customer risk model, a small neural network (MLP) that reads seven numbers about a customer
and answers low / medium / high. We train it the careless way on purpose: far too many passes over the same
records, so it starts remembering individual customers instead of the general pattern.

    uv run --group ml python -m privacy.model [--epochs 400]
writes privacy/models/risk-v1.pt (the weights) and risk-v1.npz (the same weights for numpy, plus the scaling)
"""
import argparse
import csv
from pathlib import Path

import numpy as np
import torch
from torch import nn

from privacy.customers import BANDS, DATA, FEATURES

MODELS = Path(__file__).parent / "models"


def load(path: Path) -> tuple[np.ndarray, np.ndarray, list[dict]]:
    with path.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    x = np.array([[float(r[k]) for k in FEATURES] for r in rows], dtype=np.float32)
    y = np.array([BANDS.index(r["band"]) for r in rows], dtype=np.int64)
    return x, y, rows


def network(n_in: int = len(FEATURES), hidden: int = 64) -> nn.Module:
    return nn.Sequential(nn.Linear(n_in, hidden), nn.ReLU(), nn.Linear(hidden, hidden), nn.ReLU(),
                         nn.Linear(hidden, len(BANDS)))


class Scaler:
    """Feature scaling, learned from the training data (the model sees z-scores, not raw euros and years)."""

    def __init__(self, x: np.ndarray) -> None:
        self.mean, self.std = x.mean(axis=0), x.std(axis=0) + 1e-6

    def __call__(self, x: np.ndarray) -> np.ndarray:
        return (x - self.mean) / self.std


def train(x: np.ndarray, y: np.ndarray, epochs: int, seed: int = 7) -> tuple[nn.Module, Scaler]:
    torch.manual_seed(seed)
    scaler = Scaler(x)
    model = network()
    optimiser = torch.optim.Adam(model.parameters(), lr=0.01)
    xs, ys = torch.tensor(scaler(x)), torch.tensor(y)
    for _ in range(epochs):  # the whole training set at once, again and again: memorising made easy
        optimiser.zero_grad()
        loss = nn.functional.cross_entropy(model(xs), ys)
        loss.backward()
        optimiser.step()
    return model, scaler


def probabilities(model: nn.Module, scaler: Scaler, x: np.ndarray) -> np.ndarray:
    with torch.no_grad():
        return torch.softmax(model(torch.tensor(scaler(x))), dim=1).numpy()


def export(model: nn.Module, scaler: Scaler, name: str) -> None:
    """Save for torch (.pt) and for the numpy-only gateway (.npz, Lab 73)."""
    MODELS.mkdir(exist_ok=True)
    torch.save(model.state_dict(), MODELS / f"{name}.pt")
    layers = [m for m in model if isinstance(m, nn.Linear)]
    np.savez(MODELS / f"{name}.npz", mean=scaler.mean, std=scaler.std,
             **{f"w{i}": m.weight.detach().numpy() for i, m in enumerate(layers)},
             **{f"b{i}": m.bias.detach().numpy() for i, m in enumerate(layers)})


def main() -> None:
    parser = argparse.ArgumentParser(description="Train Halcyon's risk model on the member customers.")
    parser.add_argument("--epochs", type=int, default=400)
    args = parser.parse_args()
    x, y, _ = load(DATA / "members.csv")
    hx, hy, _ = load(DATA / "holdout.csv")
    model, scaler = train(x, y, args.epochs)
    acc = (probabilities(model, scaler, x).argmax(1) == y).mean()
    hacc = (probabilities(model, scaler, hx).argmax(1) == hy).mean()
    export(model, scaler, "risk-v1")
    print(f"trained {args.epochs} epochs: accuracy on members {acc:.1%}, on holdout {hacc:.1%} -> {MODELS}/risk-v1.*")


if __name__ == "__main__":
    main()
