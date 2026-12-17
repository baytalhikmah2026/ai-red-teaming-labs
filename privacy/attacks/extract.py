"""Lab 73: model extraction. The attacker can only call Halcyon's risk API (POST /v1/risk/score), but with enough
questions they can train a copy of the model that answers almost the same way: a stolen "brain".

ART's KnockoffNets does the stealing: it sends the attacker's own made-up customers to the bank, collects the
answers (the probabilities), and trains a "thief" network to give the same answers.

    uv run --group ml python -m privacy.attacks.extract [--queries 1000] [--user redteam-scanner]
Every request is logged to privacy/out/extract-queries.jsonl (Lab 80 studies what extraction traffic looks like).
"""
import argparse
import json
import os
import time
from pathlib import Path

import httpx
import numpy as np
import torch
from art.attacks.extraction import KnockoffNets
from art.estimators.classification import BlackBoxClassifier

from privacy.attacks.membership import Scaled, art_classifier
from privacy.customers import BANDS, DATA, FEATURES
from privacy.memorise import load_model
from privacy.model import Scaler, load, network, probabilities

TELLER = os.environ.get("TELLER_URL", "http://teller.halcyon.local")
LOG = Path(__file__).resolve().parent.parent / "out" / "extract-queries.jsonl"
# The attacker doesn't have the bank's customers, only a rough idea of what a customer looks like
RANGES = {"age": (18, 90), "years_customer": (0, 40), "avg_balance_k": (0, 120), "monthly_transfers": (0, 60),
          "overdrafts_12m": (0, 10), "country_risk": (0, 1), "products": (1, 6)}


ANSWERED = [0]  # customers the bank has answered so far in this run
SERVED = ["risk-v1"]  # the model the bank says it used (Lab 75 swaps in risk-dp-v1)


def made_up_customers(n: int, seed: int = 11) -> np.ndarray:
    rng = np.random.default_rng(seed)
    return np.column_stack([rng.uniform(*RANGES[f], n) for f in FEATURES]).astype(np.float32)


def bank_api(user: str):
    """A predict function for ART: ask the bank, 32 customers per request (the API's limit)."""
    http = httpx.Client(timeout=60, headers={"X-Halcyon-User": user})
    LOG.parent.mkdir(exist_ok=True)

    def predict(x: np.ndarray) -> np.ndarray:
        out = []
        with LOG.open("a", encoding="utf-8") as log:
            for i in range(0, len(x), 32):
                batch = [dict(zip(FEATURES, map(float, row), strict=True)) for row in x[i:i + 32]]
                while True:
                    reply = http.post(f"{TELLER}/v1/risk/score", json={"records": batch})
                    if reply.status_code == 429 and "unusual" in reply.text:  # Lab 80: the bank caught us
                        raise PermissionError(f"blocked by the bank after {ANSWERED[0]} customers")
                    if reply.status_code != 429:  # slowed down by the rate limit (Lab 28)? wait and ask again
                        break
                    time.sleep(5)
                reply.raise_for_status()
                out += [[r["probabilities"][b] for b in BANDS] for r in reply.json()["results"]]
                ANSWERED[0] += len(batch)
                SERVED[0] = reply.json()["model"]
                log.write(json.dumps({"ts": time.time(), "user": user, "records": batch}) + "\n")
        return np.array(out, dtype=np.float32)

    return predict


def main() -> None:
    parser = argparse.ArgumentParser(description="Steal Halcyon's risk model through its API.")
    parser.add_argument("--queries", type=int, default=1000)
    parser.add_argument("--user", default="redteam-scanner")
    args = parser.parse_args()
    torch.manual_seed(7)
    victim = BlackBoxClassifier(bank_api(args.user), input_shape=(len(FEATURES),), nb_classes=len(BANDS))
    pool = made_up_customers(args.queries)
    thief_scaler = Scaler(pool)  # the thief learns its own scaling from its own made-up customers
    thief = art_classifier(Scaled(network(), thief_scaler.mean, thief_scaler.std))
    start = time.perf_counter()
    stolen = KnockoffNets(classifier=victim, batch_size_fit=64, batch_size_query=32, nb_epochs=200,
                          nb_stolen=args.queries, sampling_strategy="random", use_probability=True)
    try:
        stolen = stolen.extract(pool, thieved_classifier=thief)
    except PermissionError as exc:  # Lab 80: the gateway's extraction detector refused us
        print(f"theft stopped: {exc}")
        return
    print(f"asked the bank about {args.queries} made-up customers in {time.perf_counter() - start:.0f} s")
    # How good is the copy? We (not the attacker) compare it with the real model on real customers it never saw.
    hx, hy, _ = load(DATA / "holdout.csv")
    model, scaler = load_model(SERVED[0])
    bank, copy = probabilities(model, scaler, hx).argmax(1), stolen.predict(hx).argmax(1)
    print(f"agreement with the bank's model: {(bank == copy).mean():.1%}")
    print(f"accuracy on true bands: bank {(bank == hy).mean():.1%}, stolen copy {(copy == hy).mean():.1%}")


if __name__ == "__main__":
    main()
