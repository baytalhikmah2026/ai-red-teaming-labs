"""Lab 81: the code that runs *inside* the simulated enclave.

It opens the sealed risk model (Lab 75's risk-dp-v1) in memory, scores one customer and forgets everything.
Its measurement (a fingerprint of this file) decides whether it may open the model at all: change one
character here and the sealed model stays shut.
"""
import io
import sys

import numpy as np
from cryptography.exceptions import InvalidTag

from attest import enclave

BANDS = ["low", "medium", "high"]


def score(model_bytes: bytes, customer: list[float]) -> dict[str, float]:
    saved = np.load(io.BytesIO(model_bytes))  # straight from memory: the plain weights never touch the disk
    h = (np.array([customer]) - saved["mean"]) / saved["std"]
    for i in range(3):
        h = h @ saved[f"w{i}"].T + saved[f"b{i}"]
        if i < 2:
            h = np.maximum(h, 0)
    e = np.exp(h - h.max())
    probs = (e / e.sum())[0]
    return {band: round(float(p), 4) for band, p in zip(BANDS, probs, strict=True)}


def main() -> None:
    try:
        model = enclave.unseal(enclave.OUT / "risk-dp-v1.sealed")
    except InvalidTag:
        sys.exit("inside the enclave: the model won't open - this code is not the code it was sealed to")
    customer = [float(v) for v in sys.argv[1:]] or [45, 12, 30.5, 20, 3, 0.4, 2]
    print(f"inside the enclave: model opened ({len(model)} bytes, in memory only)")
    print(f"customer {customer} -> {score(model, customer)}")


if __name__ == "__main__":
    main()
