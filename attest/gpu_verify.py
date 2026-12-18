"""Lab 82: verify a (simulated) NVIDIA GPU before trusting it with a model, like `nvattest --verifier local`.

Four questions, in order:
  1. Is the evidence signed by a GPU that the vendor's root certificate vouches for?
  2. Does it answer *our* nonce (fresh, not replayed)?
  3. Do the firmware measurements equal the published reference values?
  4. Does the security state meet our policy (CC mode on, secure boot, no debugger, driver new enough)?
The answer is a set of claims, named like NVIDIA's, with one overall verdict.

    uv run python -m attest.gpu_verify [--debug | --replay | --tamper N | --fake-gpu]
"""
import argparse
import base64
import json
import secrets
import sys
from pathlib import Path

import yaml
from cryptography import x509
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec

from attest.enclave import GOLDEN, OUT
from attest.nvsim import make_evidence

POLICY = Path(__file__).resolve().parent / "policy" / "gpu.yaml"


def version(text: str) -> tuple[int, ...]:
    return tuple(int(part) for part in text.split("."))


def verify(reply: dict, nonce: str) -> dict:
    root = x509.load_pem_x509_certificate((make_evidence.GPU / "root.crt").read_bytes())
    device = x509.load_pem_x509_certificate(reply["certificate"].encode())
    body = reply["evidence"]
    policy = yaml.safe_load(POLICY.read_text(encoding="utf-8"))
    golden = yaml.safe_load(GOLDEN.read_text(encoding="utf-8"))["gpu"]
    claims = {}
    try:
        device.verify_directly_issued_by(root)  # the vendor vouches for this GPU
        claims["x-nvidia-gpu-attestation-report-cert-chain-validated"] = True
    except (ValueError, InvalidSignature):
        claims["x-nvidia-gpu-attestation-report-cert-chain-validated"] = False
    try:
        device.public_key().verify(base64.b64decode(reply["signature"]),
                                   json.dumps(body, sort_keys=True).encode(), ec.ECDSA(hashes.SHA384()))
        claims["x-nvidia-gpu-attestation-report-signature-verified"] = True
    except InvalidSignature:
        claims["x-nvidia-gpu-attestation-report-signature-verified"] = False
    claims["x-nvidia-gpu-attestation-report-nonce-match"] = body["nonce"] == nonce
    claims["measres"] = "success" if body["measurements"] == golden["measurements"] else "fail"
    claims["x-halcyon-cc-mode"] = body["cc_mode"] == policy["require"]["cc_mode"]
    claims["secboot"] = body["secboot"] is policy["require"]["secboot"]
    claims["dbgstat"] = body["dbgstat"]
    claims["x-nvidia-gpu-driver-version-ok"] = version(body["driver_version"]) >= version(policy["min_driver"])
    claims["x-nvidia-overall-att-result"] = all(
        value is True or value == "success" or value == policy["require"]["dbgstat"] for value in claims.values())
    claims["hwmodel"] = body["hwmodel"]
    claims["x-halcyon-sim"] = True
    return claims


def main() -> None:
    parser = argparse.ArgumentParser(description="Attest a simulated NVIDIA confidential GPU.")
    parser.add_argument("--debug", action="store_true", help="the GPU is in devtools mode with a debugger")
    parser.add_argument("--replay", action="store_true", help="someone replays yesterday's evidence")
    parser.add_argument("--tamper", metavar="N", help="firmware measurement N was changed")
    parser.add_argument("--fake-gpu", action="store_true", help="evidence from a device the vendor never made")
    args = parser.parse_args()
    nonce = secrets.token_hex(32)
    asked = secrets.token_hex(32) if args.replay else nonce  # a replay answers an older challenge
    if args.fake_gpu:
        reply = make_evidence.evidence(asked, gpu=fake_gpu())
    else:
        reply = make_evidence.evidence(asked, debug=args.debug, changed=args.tamper)
    claims = verify(reply, nonce)
    OUT.mkdir(exist_ok=True)
    (OUT / "gpu-result.json").write_text(json.dumps(claims, indent=2))
    for name, value in claims.items():
        print(f"  {name:55} {value}")
    ok = claims["x-nvidia-overall-att-result"]
    print(f"GPU {'TRUSTED: the model may be loaded' if ok else 'REFUSED: no model goes onto this GPU'}")
    sys.exit(0 if ok else 1)


def fake_gpu() -> Path:
    """An impostor: a device key and certificate it signed itself, which the vendor's root never vouched for."""
    folder = OUT / "nvsim-fake"
    folder.mkdir(parents=True, exist_ok=True)
    key = ec.generate_private_key(ec.SECP384R1())
    cert = make_evidence._cert(f"{make_evidence.HWMODEL} device", key, "Simulated NVIDIA Root CA", key, ca=False)
    (folder / "device.crt").write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    (folder / "device-key.der").write_bytes(key.private_bytes(
        serialization.Encoding.DER, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
    return folder


if __name__ == "__main__":
    main()
