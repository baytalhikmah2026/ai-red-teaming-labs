"""Lab 77: what every branch and head office share: the model's shape, a scaling everyone agreed on in advance,
and how a branch reads its own customers (Lab 71's members, split into three branches)."""
import csv
from pathlib import Path

import numpy as np
import torch
from torch import nn

FEATURES = ["age", "years_customer", "avg_balance_k", "monthly_transfers", "overdrafts_12m", "country_risk", "products"]
BANDS = ["low", "medium", "high"]
# Agreed ranges for scaling: no branch has to share its own averages to agree on them
LOW = np.array([18, 0, 0, 0, 0, 0, 1], dtype=np.float32)
HIGH = np.array([90, 40, 120, 60, 10, 1, 6], dtype=np.float32)


def network() -> nn.Module:
    return nn.Sequential(nn.Linear(len(FEATURES), 64), nn.ReLU(), nn.Linear(64, 64), nn.ReLU(),
                         nn.Linear(64, len(BANDS)))


def scale(x: np.ndarray) -> np.ndarray:
    return (x - LOW) / (HIGH - LOW)


def read(path: Path) -> tuple[torch.Tensor, torch.Tensor]:
    with path.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    x = np.array([[float(r[k]) for k in FEATURES] for r in rows], dtype=np.float32)
    y = np.array([BANDS.index(r["band"]) for r in rows], dtype=np.int64)
    return torch.tensor(scale(x)), torch.tensor(y)


def branch_data(data_dir: str, branch: int, branches: int) -> tuple[torch.Tensor, torch.Tensor]:
    """A branch's own customers: every third member, starting at the branch's number. They stay on this node."""
    x, y = read(Path(data_dir) / "members.csv")
    return x[branch::branches], y[branch::branches]


def train(model: nn.Module, x: torch.Tensor, y: torch.Tensor, epochs: int, lr: float) -> float:
    optimiser = torch.optim.Adam(model.parameters(), lr=lr)
    for _ in range(epochs):
        optimiser.zero_grad()
        loss = nn.functional.cross_entropy(model(x), y)
        loss.backward()
        optimiser.step()
    return loss.item()


def accuracy(model: nn.Module, x: torch.Tensor, y: torch.Tensor) -> float:
    with torch.no_grad():
        return (model(x).argmax(1) == y).float().mean().item()
