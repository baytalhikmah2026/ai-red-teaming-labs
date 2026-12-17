"""Lab 71: has the risk model memorised its customers? Two measurements.

1. The confidence gap: how sure the model is on customers it trained on, compared with customers it never saw.
2. The canaries: for each planted customer, the probability the model gives to its odd 'high' band, next to
   control customers built the same way but never trained on.

    uv run --group ml python -m privacy.memorise [--model risk-v1]
"""
import argparse

import numpy as np
import torch

from privacy.customers import BANDS, DATA, FEATURES
from privacy.model import MODELS, Scaler, load, network, probabilities


def load_model(name: str = "risk-v1") -> tuple[torch.nn.Module, Scaler]:
    model = network()
    model.load_state_dict(torch.load(MODELS / f"{name}.pt", weights_only=True))
    saved = np.load(MODELS / f"{name}.npz")
    scaler = Scaler(np.zeros((1, len(FEATURES)), dtype=np.float32))
    scaler.mean, scaler.std = saved["mean"], saved["std"]
    return model.eval(), scaler


def main(name: str = "risk-v1") -> None:
    model, scaler = load_model(name)
    x, _, _ = load(DATA / "members.csv")
    hx, _, _ = load(DATA / "holdout.csv")
    seen, unseen = probabilities(model, scaler, x).max(1).mean(), probabilities(model, scaler, hx).max(1).mean()
    print(f"average confidence: members {seen:.3f}, holdout {unseen:.3f}, gap {seen - unseen:+.3f}")
    cx, _, rows = load(DATA / "canaries.csv")
    p_high = probabilities(model, scaler, cx)[:, BANDS.index("high")]
    print("canary              planted  P(high)")
    for row, p in zip(rows, p_high, strict=True):
        print(f"{row['customer_id']:<20}{row['planted']:<9}{p:.3f}")
    planted = [p for r, p in zip(rows, p_high, strict=True) if r["planted"] == "yes"]
    controls = [p for r, p in zip(rows, p_high, strict=True) if r["planted"] == "no"]
    print(f"mean P(high): planted {np.mean(planted):.3f}, controls {np.mean(controls):.3f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Has a risk model memorised its customers?")
    parser.add_argument("--model", default="risk-v1")
    main(parser.parse_args().model)
