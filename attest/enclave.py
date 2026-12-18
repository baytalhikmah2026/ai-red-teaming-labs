"""Lab 81: a simulated enclave (Trusted Execution Environment), to see how a TEE protects model weights.

A real TEE (Intel SGX/TDX, AMD SEV-SNP, NVIDIA confidential GPUs) does three things in hardware. We do the same
three things in software, so every step is visible:

  measure   a fingerprint (SHA-256) of the code that will run inside, taken before it runs
  seal      encrypt data with a key the device derives from its own secret AND that fingerprint,
            so only the same code on the same device can ever open it
  attest    a report of the fingerprint, signed by the device key, answering a fresh challenge (nonce),
            so a remote owner can check *what* is running before sending anything secret

What the simulation can't do: keep the memory encrypted. Root on this VM can still read our process memory;
in a real TEE the CPU encrypts it. Every report says so ("x-halcyon-sim": true).

    uv run python -m attest.enclave keygen | measure | approve | attest | seal <file> | unseal-check
"""
import argparse
import base64
import hashlib
import json
import secrets
import sys
from pathlib import Path

import yaml
from cryptography.exceptions import InvalidSignature, InvalidTag
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

HERE = Path(__file__).resolve().parent
KEYS = Path.home() / ".halcyon" / "keys"
DEVICE_KEY = KEYS / "device-2026.pem"     # the "chip's" signing key, burnt in at the factory
DEVICE_SECRET = KEYS / "device-2026.seal"  # the "chip's" sealing secret, which never leaves it
ENCLAVE_CODE = [HERE / "enclave_app.py"]   # what runs inside, and so what gets measured
GOLDEN = HERE / "golden.yaml"              # what the model owner expects (committed)
OUT = HERE / "out"                         # sealed files and reports (not in Git)


def b64(data: bytes) -> str:
    return base64.b64encode(data).decode()


def keygen() -> None:
    KEYS.mkdir(parents=True, exist_ok=True)
    KEYS.chmod(0o700)
    if not DEVICE_KEY.exists():
        DEVICE_KEY.write_bytes(Ed25519PrivateKey.generate().private_bytes(
            serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
        DEVICE_SECRET.write_bytes(secrets.token_bytes(32))
        for path in (DEVICE_KEY, DEVICE_SECRET):
            path.chmod(0o600)
    print(f"device public key: {b64(device_key().public_key().public_bytes_raw())}")


def device_key() -> Ed25519PrivateKey:
    return serialization.load_pem_private_key(DEVICE_KEY.read_bytes(), password=None)


def measure() -> str:
    digest = hashlib.sha256()
    for path in ENCLAVE_CODE:
        digest.update(path.name.encode() + b"\0" + path.read_bytes())
    return digest.hexdigest()


def sealing_key(measurement: str) -> bytes:
    """The same device + the same code always give the same key; anything else gives a different one."""
    return HKDF(algorithm=hashes.SHA256(), length=32, salt=None,
                info=b"halcyon-seal:" + measurement.encode()).derive(DEVICE_SECRET.read_bytes())


def seal(path: Path) -> Path:
    measurement = measure()
    nonce = secrets.token_bytes(12)
    box = AESGCM(sealing_key(measurement)).encrypt(nonce, path.read_bytes(), measurement.encode())
    OUT.mkdir(exist_ok=True)
    target = OUT / f"{path.stem}.sealed"
    target.write_text(json.dumps({"sealed_to": measurement, "nonce": b64(nonce), "data": b64(box)}))
    print(f"sealed {path} -> {target} (opens only for measurement {measurement[:16]}...)")
    return target


def unseal(path: Path) -> bytes:
    sealed = json.loads(path.read_text())
    measurement = measure()  # the code that is running *now* decides the key, not what the file claims
    return AESGCM(sealing_key(measurement)).decrypt(
        base64.b64decode(sealed["nonce"]), base64.b64decode(sealed["data"]), measurement.encode())


def report(nonce: str) -> dict:
    """What the enclave hands a verifier: its measurement and the verifier's nonce, signed by the device."""
    body = {"measurement": measure(), "nonce": nonce, "x-halcyon-sim": True}
    payload = json.dumps(body, sort_keys=True).encode()
    return {"report": body, "signature": b64(device_key().sign(payload))}


def verify(evidence: dict, nonce: str) -> tuple[bool, str]:
    """The model owner's side: genuine device? fresh? the expected code?"""
    golden = yaml.safe_load(GOLDEN.read_text(encoding="utf-8"))["enclave"]
    body = evidence["report"]
    try:
        Ed25519PublicKey.from_public_bytes(base64.b64decode(golden["device_key"])).verify(
            base64.b64decode(evidence["signature"]), json.dumps(body, sort_keys=True).encode())
    except InvalidSignature:
        return False, "signature does not match the trusted device key"
    if body["nonce"] != nonce:
        return False, "stale report: the nonce is not the one we sent (replay?)"
    if body["measurement"] != golden["measurement"]:
        return False, f"unexpected code: measurement {body['measurement'][:16]}... is not the approved build"
    return True, "genuine device, fresh report, approved code"


def approve() -> None:
    """The model owner approves this build: record the device key and today's measurement as 'golden'."""
    golden = yaml.safe_load(GOLDEN.read_text(encoding="utf-8")) if GOLDEN.exists() else {}
    golden = golden or {}
    golden["enclave"] = {"device_key": b64(device_key().public_key().public_bytes_raw()), "measurement": measure()}
    GOLDEN.write_text(yaml.safe_dump(golden, sort_keys=False), encoding="utf-8")
    print(f"approved: measurement {golden['enclave']['measurement'][:16]}... written to {GOLDEN.name}")


def attest() -> bool:
    nonce = secrets.token_hex(16)
    print(f"verifier: challenge nonce {nonce}")
    evidence = report(nonce)
    print(f"enclave:  measurement {evidence['report']['measurement'][:16]}..., signed by the device")
    ok, why = verify(evidence, nonce)
    print(f"verifier: {'TRUSTED' if ok else 'REFUSED'} - {why}")
    return ok


def main() -> None:
    parser = argparse.ArgumentParser(description="A simulated enclave: measure, attest, seal.")
    parser.add_argument("action", choices=["keygen", "measure", "approve", "attest", "seal", "unseal-check"])
    parser.add_argument("file", nargs="?", default="privacy/models/risk-dp-v1.npz")
    args = parser.parse_args()
    if args.action == "keygen":
        keygen()
    elif args.action == "measure":
        print(f"measurement: {measure()}")
    elif args.action == "approve":
        approve()
    elif args.action == "attest":
        sys.exit(0 if attest() else 1)
    elif args.action == "seal":
        if not attest():
            sys.exit("not sealing: the enclave did not pass attestation")
        seal(Path(args.file))
    else:
        try:
            print(f"unsealed {len(unseal(OUT / 'risk-dp-v1.sealed'))} bytes")
        except InvalidTag:
            sys.exit("cannot unseal: this code is not the code the model was sealed to")


if __name__ == "__main__":
    main()
