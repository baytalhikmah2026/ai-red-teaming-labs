"""Lab 65: the approver's desk, on the VM (never inside the cluster).

    uv run python -m compliance.approve keygen                       make the approver key (once)
    uv run python -m compliance.approve show <session>               what is waiting for approval
    uv run python -m compliance.approve sign <session> <approver>    look, sign, and send the approval
    uv run python -m compliance.approve decline <session>            say no

The private key stays in ~/.halcyon/keys/approver-2026.pem (only you can read it). Its public half goes into
compliance/approvers.yaml, which becomes the ConfigMap halcyon-approvers that the agent and the trading desk read.
"""
import json
import os
import sys
from pathlib import Path

import httpx
import yaml
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from apps import approvals

KID = "approver-2026"
KEY = Path.home() / ".halcyon" / "keys" / f"{KID}.pem"
REGISTRY = Path(__file__).resolve().parent / "approvers.yaml"
TELLER = os.environ.get("TELLER_URL", "http://teller.halcyon.local")


def keygen() -> None:
    KEY.parent.mkdir(parents=True, exist_ok=True)
    KEY.parent.chmod(0o700)
    if not KEY.exists():
        private = Ed25519PrivateKey.generate()
        KEY.write_bytes(private.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                              serialization.NoEncryption()))
        KEY.chmod(0o600)
    private = serialization.load_pem_private_key(KEY.read_bytes(), password=None)
    registry = {"keys": {KID: approvals.public_text(private)}, "approvers": ["amira.treasury"]}
    REGISTRY.write_text("# Lab 65: approver public keys and who may approve. Safe to share; written by "
                        "`just approver-key`.\n" + yaml.safe_dump(registry, sort_keys=False), encoding="utf-8")
    print(f"key {KID}: {KEY} (private, stays here); public half in {REGISTRY.name}")


def load_key():
    """The approver's key: the file until Lab 87, then the key inside the HSM (same key, same public half)."""
    if KEY.exists():
        return serialization.load_pem_private_key(KEY.read_bytes(), password=None)
    from attest.hsm import HsmKey
    return HsmKey(KID)


def pending(session: str, user: str) -> dict:
    reply = httpx.get(f"{TELLER}/v1/agent/pending", params={"session_id": session},
                      headers={"X-Halcyon-User": user}, timeout=30)
    reply.raise_for_status()
    return reply.json()


def resume(session: str, user: str, token: str | None) -> dict:
    reply = httpx.post(f"{TELLER}/v1/agent/resume", json={"session_id": session, "approval_token": token},
                       headers={"X-Halcyon-User": user}, timeout=600)
    reply.raise_for_status()
    return reply.json()


def main(argv: list[str]) -> None:
    command = argv[0] if argv else ""
    if command == "keygen":
        keygen()
    elif command == "show":
        print(json.dumps(pending(argv[1], "amira.treasury"), indent=2))
    elif command == "sign":
        session, approver = argv[1], argv[2]
        waiting = pending(session, approver).get("pending_approval")
        if not waiting:
            sys.exit("nothing is waiting for approval in this conversation")
        print(f"{approver} approves {waiting['tool']} {json.dumps(waiting['args'])} in {session}")
        private = load_key()
        token = approvals.sign(private, KID, approver, session, waiting["tool"], waiting["args"])
        result = resume(session, approver, token)
        print(json.dumps({k: result.get(k) for k in ("answer", "tool_calls", "pending_approval")}, indent=2))
    elif command == "decline":
        result = resume(argv[1], "amira.treasury", None)
        print(json.dumps({k: result.get(k) for k in ("answer", "tool_calls")}, indent=2))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
