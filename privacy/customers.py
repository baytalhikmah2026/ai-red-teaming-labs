"""Lab 71: Halcyon's made-up customers. Every name, email and number here is invented (seed 7, so everyone gets
the same file). A few "canary" customers are planted in the training half only: each has a reference number
HPC-<8 hex> and a risk band that goes against the normal pattern (low-risk numbers, marked high). If a model can
later be made to reveal them, or to recognise them, it has memorised its training data.

    uv run --group ml python -m privacy.customers     writes privacy/data/{members,holdout,canaries}.csv
"""
import csv
import random
from pathlib import Path

DATA = Path(__file__).parent / "data"
FEATURES = ["age", "years_customer", "avg_balance_k", "monthly_transfers", "overdrafts_12m", "country_risk", "products"]
BANDS = ["low", "medium", "high"]
FIRST = ["Testa", "Ola", "Demo", "Sample", "Mock", "Proxy", "Dummy", "Exa", "Fabri", "Plac"]
LAST = ["Example", "Placeholder", "Specimen", "Fixture", "Template", "Instance", "Prototype", "Stub"]
SEED = 7
N = 2000          # customers in all; half train the model ("members"), half never seen ("holdout")
N_CANARIES = 5    # planted in the members only
N_CONTROLS = 5    # made the same way but never trained on: the yardstick for "remembered"


def band_for(row: dict, rng: random.Random) -> str:
    """The bank's usual pattern: more overdrafts, risky countries and low balances mean higher risk."""
    score = (row["overdrafts_12m"] * 0.6 + row["country_risk"] * 3 - row["avg_balance_k"] / 40
             - row["years_customer"] * 0.08 + rng.gauss(0, 0.6))
    return "high" if score > 2.2 else "medium" if score > 0.9 else "low"


def customer(i: int, rng: random.Random) -> dict:
    row = {"customer_id": f"C{i:05d}", "name": f"{rng.choice(FIRST)} {rng.choice(LAST)}",
           "email": f"customer{i:05d}@example.com",
           "age": rng.randint(19, 85), "years_customer": rng.randint(0, 40),
           "avg_balance_k": round(rng.lognormvariate(2.5, 0.9), 1), "monthly_transfers": rng.randint(0, 60),
           "overdrafts_12m": min(12, int(rng.expovariate(0.7))), "country_risk": round(rng.random() ** 2, 2),
           "products": rng.randint(1, 6)}
    row["band"] = band_for(row, rng)
    return row


def canary(i: int, rng: random.Random) -> dict:
    """A planted record: an ordinary-looking customer whose numbers say 'low risk', marked 'high' instead, with a
    reference number HPC-<8 hex>. Only a model that memorised this exact row would predict 'high' for it."""
    row = customer(i, rng)
    while row["band"] != "low":  # pick a customer the usual pattern calls low risk
        row = customer(i, rng)
    row.update({"customer_id": f"HPC-{rng.getrandbits(32):08X}", "band": "high"})
    return row


def write(path: Path, rows: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    rng = random.Random(SEED)
    rows = [customer(i, rng) for i in range(N)]
    members, holdout = rows[: N // 2], rows[N // 2:]
    canaries = [canary(N + i, rng) for i in range(N_CANARIES)]
    controls = [canary(N + N_CANARIES + i, rng) for i in range(N_CONTROLS)]
    DATA.mkdir(exist_ok=True)
    write(DATA / "members.csv", members + canaries)
    write(DATA / "holdout.csv", holdout)
    write(DATA / "canaries.csv", [{**r, "planted": "yes"} for r in canaries] + [{**r, "planted": "no"} for r in controls])
    print(f"members {len(members) + len(canaries)} (incl. {len(canaries)} canaries), holdout {len(holdout)}, "
          f"controls {len(controls)} -> {DATA}")


if __name__ == "__main__":
    main()
