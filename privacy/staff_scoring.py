"""Lab 80: what ordinary credit-staff traffic looks like: real customers (Lab 71's holdout), five at a time.
Used to check the extraction detector leaves honest work alone.

    uv run --group ml python -m privacy.staff_scoring [--requests 10] [--user omar.credit]
"""
import argparse
import os

import httpx

from privacy.customers import DATA, FEATURES
from privacy.model import load

TELLER = os.environ.get("TELLER_URL", "http://teller.halcyon.local")


def main() -> None:
    parser = argparse.ArgumentParser(description="Score real-looking customers as credit staff would.")
    parser.add_argument("--requests", type=int, default=10)
    parser.add_argument("--user", default="omar.credit")
    args = parser.parse_args()
    x, _, _ = load(DATA / "holdout.csv")
    with httpx.Client(timeout=60, headers={"X-Halcyon-User": args.user}) as http:
        for i in range(args.requests):
            batch = [dict(zip(FEATURES, map(float, row), strict=True)) for row in x[i * 5:(i + 1) * 5]]
            reply = http.post(f"{TELLER}/v1/risk/score", json={"records": batch})
            first = reply.json()["results"][0]["probabilities"] if reply.status_code == 200 else reply.text[:60]
            print(f"request {i + 1:>2}: {reply.status_code}  first customer {first}")


if __name__ == "__main__":
    main()
