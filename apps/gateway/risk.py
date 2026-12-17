"""Lab 73: Halcyon's customer risk model, served by Teller's gateway.

The model was trained in privacy/ (Lab 71) with torch, but the gateway never carries the heavy machine-learning
packages. The trained weights are saved as plain arrays (risk.npz), and the gateway does the same arithmetic
with numpy: scale the seven numbers, two layers with ReLU, a softmax at the end.
"""
from pathlib import Path

import numpy as np

FEATURES = ["age", "years_customer", "avg_balance_k", "monthly_transfers", "overdrafts_12m", "country_risk", "products"]
BANDS = ["low", "medium", "high"]


class RiskModel:
    def __init__(self, path: Path) -> None:
        saved = np.load(path)
        self.mean, self.std = saved["mean"], saved["std"]  # also tell Lab 80's detector what "normal" looks like
        self.layers = [(saved[f"w{i}"], saved[f"b{i}"]) for i in range(3)]
        label = path.parent / "name"  # the ConfigMap also says which model this is (just risk-model-apply)
        self.name = label.read_text(encoding="utf-8").strip() if label.exists() else path.stem

    def probabilities(self, x: np.ndarray) -> np.ndarray:
        h = (x - self.mean) / self.std
        for i, (w, b) in enumerate(self.layers):
            h = h @ w.T + b
            if i < len(self.layers) - 1:
                h = np.maximum(h, 0)  # ReLU between the layers
        e = np.exp(h - h.max(axis=1, keepdims=True))
        return e / e.sum(axis=1, keepdims=True)


_cache: dict[str, RiskModel] = {}


def load_model(path: str) -> RiskModel:
    """Read the model once; a new file (a new ConfigMap) is picked up when the Pod restarts."""
    if path not in _cache:
        _cache[path] = RiskModel(Path(path))
    return _cache[path]
