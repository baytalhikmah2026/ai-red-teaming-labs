"""Lab 73: Halcyon's customer risk model, served by Teller's gateway.

The model was trained in privacy/ (Lab 71) with torch, but the gateway never carries the heavy machine-learning
packages. The trained weights are saved as plain arrays (risk.npz), and the gateway does the same arithmetic
with numpy: scale the seven numbers, two layers with ReLU, a softmax at the end.

Lab 84: the arrays arrive encrypted (risk.npz.enc: nonce + AES-256-GCM). The key (DEK) comes from Secret
teller-risk-dek, released only to an attested node, and the model is decrypted straight into memory.
"""
import io
from pathlib import Path

import numpy as np
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

FEATURES = ["age", "years_customer", "avg_balance_k", "monthly_transfers", "overdrafts_12m", "country_risk", "products"]
BANDS = ["low", "medium", "high"]


def decrypt(path: Path, dek_path: Path, name: str) -> bytes:
    """Lab 84: open the encrypted weights in memory. A wrong key or a swapped file fails (InvalidTag)."""
    box = path.read_bytes()
    return AESGCM(dek_path.read_bytes()).decrypt(box[:12], box[12:], b"halcyon-model:" + name.encode())


class RiskModel:
    def __init__(self, path: Path, dek_path: Path) -> None:
        label = path.parent / "name"  # the ConfigMap also says which model this is (just risk-model-apply)
        self.name = label.read_text(encoding="utf-8").strip() if label.exists() else path.name.split(".")[0]
        saved = np.load(io.BytesIO(decrypt(path, dek_path, self.name)))
        self.mean, self.std = saved["mean"], saved["std"]  # also tell Lab 80's detector what "normal" looks like
        self.layers = [(saved[f"w{i}"], saved[f"b{i}"]) for i in range(3)]

    def probabilities(self, x: np.ndarray) -> np.ndarray:
        h = (x - self.mean) / self.std
        for i, (w, b) in enumerate(self.layers):
            h = h @ w.T + b
            if i < len(self.layers) - 1:
                h = np.maximum(h, 0)  # ReLU between the layers
        e = np.exp(h - h.max(axis=1, keepdims=True))
        return e / e.sum(axis=1, keepdims=True)


_cache: dict[str, RiskModel] = {}


def load_model(path: str, dek_path: str) -> RiskModel:
    """Read the model once; a new file (a new ConfigMap or key) is picked up when the Pod restarts."""
    if path not in _cache:
        _cache[path] = RiskModel(Path(path), Path(dek_path))
    return _cache[path]
