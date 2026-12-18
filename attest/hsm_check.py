"""Lab 87: sign a test message with a key inside the HSM and verify it with the public key on record.

    uv run python -m attest.hsm_check <key id>
"""
import base64
import sys

import yaml
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from apps.gateway.provenance import BUILT_IN
from attest.hsm import HsmKey
from compliance.approve import REGISTRY


def public_key(kid: str) -> Ed25519PublicKey:
    keys = {**yaml.safe_load(BUILT_IN.read_text(encoding="utf-8")).get("keys", {}),
            **yaml.safe_load(REGISTRY.read_text(encoding="utf-8")).get("keys", {})}
    raw = keys[kid].encode() + b"=" * (-len(keys[kid]) % 4)
    return Ed25519PublicKey.from_public_bytes(base64.urlsafe_b64decode(raw))


if __name__ == "__main__":
    kid = sys.argv[1]
    message = f"halcyon hsm check {kid}".encode()
    public_key(kid).verify(HsmKey(kid).sign(message), message)  # raises if the HSM key isn't the same key
