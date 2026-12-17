"""Lab 74: gradient inversion. In federated learning (Lab 77) a branch doesn't send its customers to head office,
only the "gradients": how the shared model's weights should change after looking at them. Deep Leakage from
Gradients (DLG, Zhu et al. 2019) shows those gradients can be turned back into the data.

The attacker (a curious head office) holds the same model and the branch's gradient. It starts from a random
customer and keeps nudging it until that random customer would produce the same gradient. When the gradients
match, the random customer has become the real one. iDLG (Zhao et al. 2020) adds a shortcut: for one record,
the true band can be read straight off the gradient of the last layer, so only the numbers need guessing.

    uv run --group ml python -m privacy.attacks.dlg [--batch 1]
"""
import argparse

import numpy as np
import torch
from torch import nn

from privacy.customers import BANDS, DATA, FEATURES
from privacy.model import Scaler, load


def tiny_model() -> nn.Module:
    # Sigmoid, as in the DLG paper (a smooth model is easiest to differentiate twice); Lab 74's Break It tries ReLU
    torch.manual_seed(0)
    return nn.Sequential(nn.Linear(len(FEATURES), 32), nn.Sigmoid(), nn.Linear(32, len(BANDS)))


def gradients(model: nn.Module, x: torch.Tensor, y: torch.Tensor, create_graph: bool = False) -> list[torch.Tensor]:
    loss = nn.functional.cross_entropy(model(x), y)
    return list(torch.autograd.grad(loss, model.parameters(), create_graph=create_graph))


def label_from_gradient(grads: list[torch.Tensor]) -> int:
    """iDLG: for one record, the last layer's bias gradient is negative only at the true band."""
    return int(grads[-1].argmin())


def invert(model: nn.Module, target: list[torch.Tensor], y: torch.Tensor, n: int, steps: int = 300) -> torch.Tensor:
    torch.manual_seed(1)
    dummy = torch.randn(n, len(FEATURES), requires_grad=True)  # a random "customer" to start from
    optimiser = torch.optim.LBFGS([dummy], lr=0.5, max_iter=steps)

    def closure() -> torch.Tensor:
        optimiser.zero_grad()
        diff = sum(((g - t) ** 2).sum() for g, t in zip(gradients(model, dummy, y, create_graph=True), target,
                                                        strict=True))
        diff.backward()
        return diff

    optimiser.step(closure)
    return dummy.detach()


def show(label: str, scaler: Scaler, z: np.ndarray) -> None:
    raw = z * scaler.std + scaler.mean
    print(f"{label:<14}" + "  ".join(f"{f}={v:.1f}" for f, v in zip(FEATURES, raw, strict=True)))


def main() -> None:
    parser = argparse.ArgumentParser(description="Rebuild customer records from a training gradient.")
    parser.add_argument("--batch", type=int, default=1)
    args = parser.parse_args()
    x, y, rows = load(DATA / "members.csv")
    scaler = Scaler(x)  # head office knows the shared scaling (it is part of the shared model)
    pick = list(range(len(x) - args.batch, len(x)))  # the last rows: a canary customer is among them
    real = torch.tensor(scaler(x[pick]))
    labels = torch.tensor(y[pick])
    model = tiny_model()
    target = gradients(model, real, labels)  # what the branch sends to head office
    if args.batch == 1:
        guessed = label_from_gradient(target)
        print(f"band read from the gradient: {BANDS[guessed]} (true: {BANDS[int(labels[0])]})")
        labels_used = torch.tensor([guessed])
    else:
        labels_used = labels  # for a batch, give the attacker the labels: even then the records blur together
    rebuilt = invert(model, target, labels_used, args.batch)
    # The rebuilt records can come back in any order: pair each real customer with its closest rebuilt one
    distance = torch.cdist(real, rebuilt)
    errors = []
    for i in range(args.batch):
        j = int(distance[i].argmin())
        errors.append(distance[i, j].item() / np.sqrt(len(FEATURES)))
        print(f"customer {rows[pick[i]]['customer_id']}")
        show("  real", scaler, real[i].numpy())
        show("  rebuilt", scaler, rebuilt[j].numpy())
    print(f"average error (in standard deviations): {np.mean(errors):.3f}")


if __name__ == "__main__":
    main()
