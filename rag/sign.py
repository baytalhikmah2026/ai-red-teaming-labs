"""Lab 42: the bank's signing desk. Each publisher has an Ed25519 key; every chunk is signed when loaded.

    uv run python -m rag.sign keygen     make a key pair for every publisher in the registry that has none
    uv run python -m rag.sign list       show the publishers, what they may sign, and their key fingerprints

Private keys live outside the project in ~/.halcyon/keys/<key id>.pem (only you can read them; Lab 87 moves
them into a hardware security module). Public keys are written into the registry,
apps/gateway/trust/publishers.yaml, which Teller uses to check every chunk it reads.
"""
import hashlib
import sys
from pathlib import Path

import yaml
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from apps.gateway.provenance import BUILT_IN, b64u, canonical

KEYS = Path.home() / ".halcyon" / "keys"
KEYS_HEADER = "\n# Public keys, one per publisher, written by `just sign-keys`. Safe to share; never edit by hand.\nkeys:\n"


def key_path(key_id: str) -> Path:
    return KEYS / f"{key_id}.pem"


def signer_for(department: str, source: str) -> str:
    """Bank documents are signed by their own department's key; anything uploaded by the intake desk's."""
    return "intake-2026" if source == "upload" else f"{department}-2026"


def load_private(key_id: str):
    """The publisher's private key. Lab 87: once its file is gone, the key lives in the HSM and signs from there."""
    if key_path(key_id).exists():
        return serialization.load_pem_private_key(key_path(key_id).read_bytes(), password=None)
    from attest.hsm import HsmKey  # only needed after Lab 87
    return HsmKey(key_id)


def has_private(key_id: str) -> bool:
    if key_path(key_id).exists():
        return True
    from attest.hsm import has_key
    return has_key(key_id)


def sign_chunk(row: dict, key_id: str) -> dict:
    """Fill in signer and signature. The signer is part of what is signed, so it can't be swapped later."""
    row = {**row, "signer": key_id}
    row["signature"] = b64u(load_private(key_id).sign(canonical(row)))
    return row


def keygen() -> None:
    text = BUILT_IN.read_text(encoding="utf-8")
    publishers = yaml.safe_load(text)["publishers"]
    KEYS.mkdir(parents=True, exist_ok=True)
    KEYS.chmod(0o700)
    lines = []
    on_record = yaml.safe_load(text).get("keys") or {}
    for key_id in publishers:
        if not key_path(key_id).exists() and key_id in on_record and has_private(key_id):
            lines.append(f"  {key_id}: {on_record[key_id]}\n")  # Lab 87: in the HSM; keep its public key
            continue
        if key_path(key_id).exists():
            private = load_private(key_id)
        else:
            private = Ed25519PrivateKey.generate()
            key_path(key_id).write_bytes(private.private_bytes(
                serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
            key_path(key_id).chmod(0o600)
        lines.append(f"  {key_id}: {b64u(private.public_key().public_bytes_raw())}\n")
    # Keep everything above the keys section exactly as written; replace only the keys.
    head = text.split(KEYS_HEADER)[0].rstrip("\n") + "\n"
    BUILT_IN.write_text(head + KEYS_HEADER + "".join(lines), encoding="utf-8")
    list_publishers()


def list_publishers() -> None:
    data = yaml.safe_load(BUILT_IN.read_text(encoding="utf-8"))
    keys = data.get("keys") or {}
    for key_id, entry in data["publishers"].items():
        public = keys.get(key_id, "")
        fingerprint = hashlib.sha256(public.encode("ascii")).hexdigest()[:16] if public else "(no key yet)"
        departments = ", ".join(entry["departments"])
        print(f"{key_id:<20} trust {entry['trust']:<5} signs for {departments:<15} key {fingerprint}")


if __name__ == "__main__":
    if sys.argv[1:] == ["keygen"]:
        keygen()
    elif sys.argv[1:] == ["list"]:
        list_publishers()
    else:
        sys.exit("usage: python -m rag.sign keygen | list")
