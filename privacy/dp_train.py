"""Lab 75: train the risk model with differential privacy (DP-SGD, with Opacus).

Two changes to ordinary training, done by Opacus's PrivacyEngine:
  1. every customer's influence on each update is capped (each per-customer gradient is "clipped" to a maximum
     size, max_grad_norm), so no single customer can pull the model far;
  2. random noise is added to every update, enough to hide whether any one customer was there at all.
The privacy budget epsilon (ε) says how much any one customer can change what the model learns: smaller is more
private. delta (δ) is the small chance the promise fails; it must be well below 1 / number of customers.

    uv run --group ml python -m privacy.dp_train --epsilon 3 [--name risk-dp-v1]
"""
import argparse
import warnings

import numpy as np
import torch
from opacus import PrivacyEngine
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

from privacy.customers import DATA
from privacy.model import Scaler, export, load, network, probabilities

DELTA = 1e-5          # far below 1 / 1,005 customers
MAX_GRAD_NORM = 1.0   # the cap on each customer's gradient
EPOCHS = 30
BATCH = 64


def dp_train(x: np.ndarray, y: np.ndarray, epsilon: float, seed: int = 7) -> tuple[nn.Module, Scaler, float, float]:
    torch.manual_seed(seed)
    scaler = Scaler(x)
    model = network()
    optimiser = torch.optim.SGD(model.parameters(), lr=0.5)
    loader = DataLoader(TensorDataset(torch.tensor(scaler(x)), torch.tensor(y)), batch_size=BATCH, shuffle=True)
    engine = PrivacyEngine()  # accountant "prv" (Opacus's default) keeps track of the budget spent
    model, optimiser, loader = engine.make_private_with_epsilon(
        module=model, optimizer=optimiser, data_loader=loader, target_epsilon=epsilon, target_delta=DELTA,
        epochs=EPOCHS, max_grad_norm=MAX_GRAD_NORM)
    for _ in range(EPOCHS):
        for xb, yb in loader:
            if len(xb) == 0:  # Poisson sampling can hand out an empty batch now and then
                continue
            optimiser.zero_grad()
            nn.functional.cross_entropy(model(xb), yb).backward()
            optimiser.step()
    # Opacus wraps the model (GradSampleModule); the plain network is inside it, in _module
    return model._module, scaler, engine.get_epsilon(DELTA), optimiser.noise_multiplier


def main() -> None:
    parser = argparse.ArgumentParser(description="Train the risk model with differential privacy.")
    parser.add_argument("--epsilon", type=float, default=3.0)
    parser.add_argument("--name", default="risk-dp-v1")
    args = parser.parse_args()
    warnings.filterwarnings("ignore", category=UserWarning)  # Opacus's notes about secure random numbers
    x, y, _ = load(DATA / "members.csv")
    hx, hy, _ = load(DATA / "holdout.csv")
    model, scaler, spent, sigma = dp_train(x, y, args.epsilon)
    acc = (probabilities(model, scaler, x).argmax(1) == y).mean()
    hacc = (probabilities(model, scaler, hx).argmax(1) == hy).mean()
    export(model, scaler, args.name)
    print(f"target ε {args.epsilon}: spent ε {spent:.2f} (δ {DELTA}), noise multiplier {sigma:.2f}, "
          f"clip {MAX_GRAD_NORM}, {EPOCHS} epochs -> accuracy members {acc:.1%}, holdout {hacc:.1%}")


if __name__ == "__main__":
    main()
