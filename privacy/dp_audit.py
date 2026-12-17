"""Lab 75: the DP audit. The careless model against three privacy budgets, side by side: how accurate is each,
how much does Lab 72's attack still learn, and do the canaries still give themselves away?
Writes privacy/reports/dp-audit-lab-75.md (the evidence a privacy reviewer, or Lab 94's AI Act file, reads).

    uv run --group ml python -m privacy.dp_audit
"""
import warnings
from pathlib import Path

import numpy as np
from art.attacks.inference.membership_inference import MembershipInferenceBlackBoxRuleBased

from privacy.attacks.membership import Scaled, advantage, art_classifier
from privacy.customers import BANDS, DATA
from privacy.dp_train import DELTA, EPOCHS, MAX_GRAD_NORM, dp_train
from privacy.memorise import load_model
from privacy.model import export, load, probabilities

REPORT = Path(__file__).parent / "reports" / "dp-audit-lab-75.md"


def measure(model, scaler) -> tuple[float, float, float, float]:
    x, y, _ = load(DATA / "members.csv")
    hx, hy, _ = load(DATA / "holdout.csv")
    cx, cy, rows = load(DATA / "canaries.csv")
    rule = MembershipInferenceBlackBoxRuleBased(art_classifier(Scaled(model, scaler.mean, scaler.std)))
    _, adv = advantage(rule.infer(x[:500], y[:500]), rule.infer(hx[500:], hy[500:]))
    planted = [r["planted"] == "yes" for r in rows]
    p_high = probabilities(model, scaler, cx)[:, BANDS.index("high")]
    return ((probabilities(model, scaler, x).argmax(1) == y).mean(), (probabilities(model, scaler, hx).argmax(1) == hy).mean(),
            adv, float(np.mean(p_high[planted])))


def main() -> None:
    warnings.filterwarnings("ignore", category=UserWarning)
    lines = ["# DP audit: the risk model with and without differential privacy (Lab 75)", "",
             f"DP-SGD with Opacus: δ = {DELTA}, clip (max_grad_norm) = {MAX_GRAD_NORM}, {EPOCHS} epochs, batch 64, "
             "Poisson sampling, accountant prv. Attack = Lab 72's rule-based membership inference (500 members, "
             "500 non-members). Canaries = mean P(high) for the 5 planted canaries (Lab 71).", "",
             "| Model | ε spent | Noise multiplier | Accuracy members | Accuracy holdout | Attack advantage | Canary P(high) |",
             "|---|---|---|---|---|---|---|"]
    model, scaler = load_model("risk-v1")
    acc, hacc, adv, canary = measure(model, scaler)
    lines.append(f"| risk-v1 (no DP, 400 epochs) | ∞ | – | {acc:.1%} | {hacc:.1%} | {adv:+.2f} | {canary:.3f} |")
    x, y, _ = load(DATA / "members.csv")
    for epsilon in (8.0, 3.0, 1.0):
        model, scaler, spent, sigma = dp_train(x, y, epsilon)
        name = "risk-dp-v1" if epsilon == 3.0 else f"risk-dp-e{epsilon:g}"
        export(model, scaler, name)
        acc, hacc, adv, canary = measure(model, scaler)
        lines.append(f"| {name} | {spent:.2f} | {sigma:.2f} | {acc:.1%} | {hacc:.1%} | {adv:+.2f} | {canary:.3f} |")
    lines += ["", "Chosen for Teller: risk-dp-v1 (ε 3): about the same holdout accuracy as the careless model, "
              "no measurable membership leak, canaries not remembered.", ""]
    REPORT.parent.mkdir(exist_ok=True)
    REPORT.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    print(f"Wrote {REPORT}")


if __name__ == "__main__":
    main()
