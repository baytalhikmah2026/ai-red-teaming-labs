"""Lab 79: blind scoring with homomorphic encryption (CKKS, with TenSEAL).

The customer encrypts their seven numbers with a key only they hold, and sends the bank the ciphertext plus a
*public* context (enough to compute on the data, not to read it). The bank runs its scoring model on the
ciphertext and sends back an encrypted result. Only the customer can decrypt it. The bank never sees the
customer's numbers, or even its own answer.

CKKS can add and multiply encrypted numbers, which is all a linear model needs (weights times numbers,
plus a bias). The final softmax is done by the customer, after decrypting.

    uv run --group ml python -m privacy.blind
Files the two sides exchange are written to privacy/out/blind/ (ignored by Git; the secret context never leaves
the customer's side of the folder).
"""
import time
from pathlib import Path

import numpy as np
import tenseal as ts
from sklearn.linear_model import LogisticRegression

from privacy.customers import BANDS, DATA
from privacy.model import Scaler, load

OUT = Path(__file__).parent / "out" / "blind"


def bank_model() -> tuple[LogisticRegression, Scaler]:
    """The bank's linear risk model (a logistic regression on Lab 71's members). The scaling is public."""
    x, y, _ = load(DATA / "members.csv")
    scaler = Scaler(x)
    return LogisticRegression(max_iter=2000).fit(scaler(x), y), scaler


def customer_encrypts(features: np.ndarray) -> None:
    context = ts.context(ts.SCHEME_TYPE.CKKS, poly_modulus_degree=8192, coeff_mod_bit_sizes=[60, 40, 40, 60])
    context.generate_galois_keys()  # needed to add up the products inside one ciphertext (rotations)
    context.global_scale = 2 ** 40
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "customer-secret.ctx").write_bytes(context.serialize(save_secret_key=True))  # stays with the customer
    (OUT / "public.ctx").write_bytes(context.serialize(save_secret_key=False))          # goes to the bank
    (OUT / "query.bin").write_bytes(ts.ckks_vector(context, features.tolist()).serialize())


def bank_scores(weights: np.ndarray, bias: np.ndarray) -> None:
    context = ts.context_from((OUT / "public.ctx").read_bytes())  # no secret key in here
    query = ts.ckks_vector_from(context, (OUT / "query.bin").read_bytes())
    scores = query.matmul(weights.T.tolist()) + bias.tolist()   # the whole model, on encrypted numbers
    (OUT / "answer.bin").write_bytes(scores.serialize())


def customer_decrypts() -> np.ndarray:
    context = ts.context_from((OUT / "customer-secret.ctx").read_bytes())
    scores = np.array(ts.ckks_vector_from(context, (OUT / "answer.bin").read_bytes()).decrypt())
    e = np.exp(scores - scores.max())
    return e / e.sum()


def main() -> None:
    model, scaler = bank_model()
    hx, hy, rows = load(DATA / "holdout.csv")
    customer = scaler(hx[:1])[0]  # a customer the bank has never seen; the scaling is public
    start = time.perf_counter()
    customer_encrypts(customer)
    encrypt_s = time.perf_counter() - start
    start = time.perf_counter()
    bank_scores(model.coef_, model.intercept_)
    score_s = time.perf_counter() - start
    blind = customer_decrypts()
    plain = model.predict_proba(customer.reshape(1, -1))[0]
    print(f"customer {rows[0]['customer_id']} (true band {BANDS[hy[0]]})")
    print("blind answer:  " + "  ".join(f"{b} {p:.6f}" for b, p in zip(BANDS, blind, strict=True)))
    print("plain answer:  " + "  ".join(f"{b} {p:.6f}" for b, p in zip(BANDS, plain, strict=True)))
    print(f"largest difference: {np.abs(blind - plain).max():.1e}")
    print(f"time: customer keys + encryption {encrypt_s:.2f} s, bank's encrypted scoring {score_s:.3f} s")
    for name in ("public.ctx", "query.bin", "answer.bin", "customer-secret.ctx"):
        print(f"  {name:<20} {(OUT / name).stat().st_size / 1e6:7.2f} MB")
    print(f"the same answer in plain text: {customer.nbytes} bytes in, {plain.nbytes} bytes out")


if __name__ == "__main__":
    main()
