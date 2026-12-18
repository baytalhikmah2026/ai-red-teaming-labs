"""Lab 83: remote attestation of our node: a fresh TPM quote, checked, replayed and compared with golden values.

  1. challenge  a random nonce
  2. quote      the TPM signs PCRs 9 and 14 together with the nonce, using an attestation key (AK) under its
                endorsement key (EK), which belongs to this one TPM
  3. check      tpm2_checkquote: signature, nonce and PCR digest
  4. replay     recompute PCRs 9 and 14 from the event log; they must equal the quoted ones
  5. compare    every event against the approved values in attest/golden.yaml
The verdict is signed by the verifier (Ed25519 JWT, 5 minutes): "affirming" or "contraindicated".
The gate (attest/gate.py) releases keys only on a fresh "affirming" result.

    uv run python -m attest.verifier keygen | approve | attest
"""
import base64
import hashlib
import json
import os
import re
import secrets
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import jwt
import yaml
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from attest.enclave import GOLDEN, KEYS, OUT
from attest.measure import EVENTLOG, tpm

NODE = os.environ.get("HALCYON_NODE", socket.gethostname())
VERIFIER_KEY = KEYS / "verifier-2026.pem"
ISSUER = "halcyon-verifier"
LIFETIME_S = 300
PCRS = "sha256:9,14"


def keygen() -> None:
    KEYS.mkdir(parents=True, exist_ok=True)
    if not VERIFIER_KEY.exists():
        VERIFIER_KEY.write_bytes(Ed25519PrivateKey.generate().private_bytes(
            serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
        VERIFIER_KEY.chmod(0o600)
    print("verifier key ready:", VERIFIER_KEY)


def verifier_public() -> str:
    key = serialization.load_pem_private_key(VERIFIER_KEY.read_bytes(), password=None)
    return base64.b64encode(key.public_key().public_bytes_raw()).decode()


def make_ak(folder: Path) -> str:
    """EK and AK, freshly loaded. With no resource manager, free the TPM's slots after each step."""
    tpm("tpm2_flushcontext", "-t")
    tpm("tpm2_createek", "-c", f"{folder}/ek.ctx", "-G", "ecc", "-u", f"{folder}/ek.pub")
    tpm("tpm2_flushcontext", "-t")
    tpm("tpm2_createak", "-C", f"{folder}/ek.ctx", "-c", f"{folder}/ak.ctx", "-G", "ecc", "-g", "sha256",
        "-s", "ecdsa", "-u", f"{folder}/ak.pub", "-f", "pem", "-n", f"{folder}/ak.name")
    tpm("tpm2_flushcontext", "-t")
    tpm("tpm2_flushcontext", "-s")
    return hashlib.sha256(Path(f"{folder}/ek.pub").read_bytes()).hexdigest()


def replay(events: list[dict]) -> dict[int, str]:
    pcrs = {9: bytes(32), 14: bytes(32)}
    for event in events:
        pcrs[event["pcr"]] = hashlib.sha256(pcrs[event["pcr"]] + bytes.fromhex(event["sha256"])).digest()
    return {pcr: value.hex() for pcr, value in pcrs.items()}


def approve() -> None:
    """Enrol this node: its TPM's EK and today's measured boot become the golden values."""
    with tempfile.TemporaryDirectory() as folder:
        ek = make_ak(Path(folder))
    golden = yaml.safe_load(GOLDEN.read_text(encoding="utf-8")) or {}
    events = json.loads(EVENTLOG.read_text())
    golden["nodes"] = golden.get("nodes") or {}
    golden["nodes"][NODE] = {"ek_sha256": ek, "events": {e["name"]: e["sha256"] for e in events}}
    golden["verifier_key"] = verifier_public()
    GOLDEN.write_text(yaml.safe_dump(golden, sort_keys=False), encoding="utf-8")
    print(f"enrolled {NODE}: EK {ek[:16]}..., {len(events)} boot events approved")


def attest() -> dict:
    nonce = secrets.token_hex(16)
    golden = yaml.safe_load(GOLDEN.read_text(encoding="utf-8"))["nodes"][NODE]
    events = json.loads(EVENTLOG.read_text())
    reasons = []
    with tempfile.TemporaryDirectory() as folder:
        ek = make_ak(Path(folder))
        tpm("tpm2_quote", "-c", f"{folder}/ak.ctx", "-l", PCRS, "-q", nonce, "-m", f"{folder}/quote.msg",
            "-s", f"{folder}/quote.sig", "-o", f"{folder}/quote.pcrs", "-g", "sha256")
        tpm("tpm2_flushcontext", "-t")
        try:
            checked = tpm("tpm2_checkquote", "-u", f"{folder}/ak.pub", "-m", f"{folder}/quote.msg",
                          "-s", f"{folder}/quote.sig", "-f", f"{folder}/quote.pcrs", "-g", "sha256", "-q", nonce)
        except subprocess.CalledProcessError:
            checked = ""
            reasons.append("quote signature or nonce did not verify")
    quoted = {int(m[0]): m[1].lower() for m in re.findall(r"^\s+(\d+)\s*:\s*0x([0-9A-Fa-f]{64})", checked, re.M)}
    if ek != golden["ek_sha256"]:
        reasons.append("not the TPM we enrolled (different EK)")
    if quoted and replay(events) != quoted:
        reasons.append("event log does not replay to the quoted PCRs")
    for event in events:
        if golden["events"].get(event["name"]) != event["sha256"]:
            reasons.append(f"{event['name']} differs from the approved value")
    now = int(time.time())
    claims = {"iss": ISSUER, "sub": NODE, "iat": now, "exp": now + LIFETIME_S, "nonce": nonce,
              "status": "contraindicated" if reasons else "affirming", "reasons": reasons,
              "pcrs": quoted, "x-halcyon-swtpm": True}
    key = serialization.load_pem_private_key(VERIFIER_KEY.read_bytes(), password=None)
    OUT.mkdir(exist_ok=True)
    (OUT / f"{NODE}.jwt").write_text(jwt.encode(claims, key, algorithm="EdDSA"))
    return claims


def main() -> None:
    action = sys.argv[1] if len(sys.argv) > 1 else "attest"
    if action == "keygen":
        keygen()
    elif action == "approve":
        approve()
    else:
        claims = attest()
        print(f"node {claims['sub']}: {claims['status'].upper()}")
        for reason in claims["reasons"]:
            print(f"  - {reason}")
        print(f"signed result: attest/out/{claims['sub']}.jwt (valid {LIFETIME_S // 60} minutes)")
        sys.exit(0 if claims["status"] == "affirming" else 1)


if __name__ == "__main__":
    main()
