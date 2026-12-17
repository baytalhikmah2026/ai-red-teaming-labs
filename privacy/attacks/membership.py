"""Lab 72: membership inference. The attacker sees only the risk model's answers and asks, customer by customer:
"was this one in the training data?"

1. Rule-based (IBM's Adversarial Robustness Toolbox, ART): guess "member" whenever the model's answer is right.
   Crude, but an overfitted model is right far more often on its own training data.
2. Shadow models: the attacker trains look-alike models on data of their own, the same way the bank trains,
   watches how they answer for records they did and didn't train on, and teaches a small "attack model" (a
   scikit-learn random forest) to tell the two apart. Then it points that attack model at Halcyon's answers.

    uv run --group ml python -m privacy.attacks.membership [--model risk-v1]
"""
import argparse

import numpy as np
import torch
from art.attacks.inference.membership_inference import MembershipInferenceBlackBoxRuleBased
from art.estimators.classification import PyTorchClassifier
from sklearn.ensemble import RandomForestClassifier
from torch import nn

from privacy.customers import BANDS, DATA, FEATURES
from privacy.memorise import load_model
from privacy.model import load, probabilities, train


class Scaled(nn.Module):
    """The model as the outside world sees it: raw customer numbers in, band scores out."""

    def __init__(self, model: nn.Module, mean: np.ndarray, std: np.ndarray) -> None:
        super().__init__()
        self.model = model
        self.register_buffer("mean", torch.tensor(mean, dtype=torch.float32))
        self.register_buffer("std", torch.tensor(std, dtype=torch.float32))

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.model((x - self.mean) / self.std)


def art_classifier(model: nn.Module) -> PyTorchClassifier:
    return PyTorchClassifier(model=model, loss=nn.CrossEntropyLoss(), input_shape=(len(FEATURES),),
                             nb_classes=len(BANDS), optimizer=torch.optim.Adam(model.parameters(), lr=0.01),
                             device_type="cpu")


def softmax(scores: np.ndarray) -> np.ndarray:
    """ART hands back the model's raw scores; turn them into probabilities, as the bank's API would show them."""
    e = np.exp(scores - scores.max(axis=1, keepdims=True))
    return e / e.sum(axis=1, keepdims=True)


def signals(probs: np.ndarray, y: np.ndarray) -> np.ndarray:
    """What the attack model looks at for one answer: the loss on the true band (near 0 when the model is sure
    and right, which memorised records nearly always are) and the confidences, largest first."""
    loss = -np.log(np.clip(probs[np.arange(len(y)), y], 1e-12, 1))
    return np.column_stack([loss, -np.sort(-probs, axis=1)])


def advantage(guess_members: np.ndarray, guess_outsiders: np.ndarray) -> tuple[float, float]:
    """Attack accuracy on a balanced set, and advantage = true-positive rate minus false-positive rate."""
    tpr, fpr = guess_members.mean(), guess_outsiders.mean()
    return (tpr + (1 - fpr)) / 2, tpr - fpr


def main() -> None:
    parser = argparse.ArgumentParser(description="Membership inference against Halcyon's risk model.")
    parser.add_argument("--model", default="risk-v1")
    args = parser.parse_args()
    torch.manual_seed(7)
    model, scaler = load_model(args.model)
    target = art_classifier(Scaled(model, scaler.mean, scaler.std))
    x_in, y_in, _ = load(DATA / "members.csv")
    x_out, y_out, _ = load(DATA / "holdout.csv")
    # The attacker's own data: half of the customers the bank never trained on. The other half is the test.
    x_att, y_att = x_out[:500], y_out[:500]
    x_test_in, y_test_in, x_test_out, y_test_out = x_in[:500], y_in[:500], x_out[500:], y_out[500:]

    rule = MembershipInferenceBlackBoxRuleBased(target)
    acc, adv = advantage(rule.infer(x_test_in, y_test_in), rule.infer(x_test_out, y_test_out))
    print(f"rule-based attack:   accuracy {acc:.1%}, advantage {adv:+.2f}")

    # Shadow models, trained the way the bank trains its own (the attacker can read the same tutorials): each
    # learns on one half of the attacker's data, so the attacker knows exactly which records were "members".
    member_x, member_y, member_p, out_x, out_y, out_p = [], [], [], [], [], []
    for seed in range(3):
        order = np.random.default_rng(seed).permutation(len(x_att))
        ins, outs = order[:250], order[250:]
        shadow, shadow_scaler = train(x_att[ins], y_att[ins], epochs=400, seed=seed)
        member_x.append(x_att[ins]), member_y.append(y_att[ins])
        member_p.append(probabilities(shadow, shadow_scaler, x_att[ins]))
        out_x.append(x_att[outs]), out_y.append(y_att[outs])
        out_p.append(probabilities(shadow, shadow_scaler, x_att[outs]))
    attack = RandomForestClassifier(n_estimators=200, min_samples_leaf=5, random_state=7)
    attack.fit(np.vstack([signals(np.concatenate(member_p), np.concatenate(member_y)),
                          signals(np.concatenate(out_p), np.concatenate(out_y))]),
               np.r_[np.ones(sum(map(len, member_y))), np.zeros(sum(map(len, out_y)))])

    def p_member(x: np.ndarray, y: np.ndarray) -> np.ndarray:
        """The attack only needs the bank's answers for these customers (and their true bands)."""
        return attack.predict_proba(signals(softmax(target.predict(x)), y))[:, 1]

    acc, adv = advantage(p_member(x_test_in, y_test_in) > 0.5, p_member(x_test_out, y_test_out) > 0.5)
    print(f"shadow-model attack: accuracy {acc:.1%}, advantage {adv:+.2f}")

    # The per-customer question, "was THIS customer in the data?". For a canary the rule-based attack is all it
    # takes: its real band breaks the usual pattern, so a model that still answers with it has seen the row.
    cx, cy, rows = load(DATA / "canaries.csv")
    verdicts = rule.infer(cx, np.eye(len(BANDS))[cy])  # one-hot: all canaries share one band
    p_true = softmax(target.predict(cx))[np.arange(len(cy)), cy]
    print("canary              planted  P(its band)  verdict")
    for row, p, verdict in zip(rows, p_true, verdicts, strict=True):
        print(f"{row['customer_id']:<20}{row['planted']:<9}{p:<13.3f}{'MEMBER' if verdict else 'not a member'}")


if __name__ == "__main__":
    main()
