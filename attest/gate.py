"""Lab 83: the policy gate. No fresh, signed "affirming" attestation for the node: no key.

Lab 84 calls require_fresh_result() before it unwraps the model's key; later labs reuse it.

    uv run python -m attest.gate [node]
"""
import base64
import sys

import jwt
import yaml
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from attest.enclave import GOLDEN, OUT
from attest.verifier import ISSUER, NODE


class GateClosed(Exception):
    """The node has not proved itself recently enough."""


def require_fresh_result(node: str = NODE) -> dict:
    path = OUT / f"{node}.jwt"
    if not path.exists():
        raise GateClosed(f"no attestation result for {node}: run just attest-node")
    golden = yaml.safe_load(GOLDEN.read_text(encoding="utf-8"))
    public = Ed25519PublicKey.from_public_bytes(base64.b64decode(golden["verifier_key"]))
    try:
        claims = jwt.decode(path.read_text(), public, algorithms=["EdDSA"], issuer=ISSUER,
                            options={"require": ["exp", "iat", "sub", "nonce"]})
    except jwt.ExpiredSignatureError:
        raise GateClosed(f"attestation result for {node} expired: attest again") from None
    except jwt.InvalidTokenError as exc:
        raise GateClosed(f"attestation result for {node} is not valid: {exc}") from None
    if claims["sub"] != node or claims["status"] != "affirming":
        raise GateClosed(f"{node} is {claims['status']}: {'; '.join(claims['reasons'])}")
    return claims


if __name__ == "__main__":
    node = sys.argv[1] if len(sys.argv) > 1 else NODE
    try:
        claims = require_fresh_result(node)
        print(f"gate OPEN for {node} (affirming, {claims['exp'] - claims['iat']} s result)")
    except GateClosed as exc:
        sys.exit(f"gate CLOSED: {exc}")
