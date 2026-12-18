"""Lab 82: the GPU's side of NVIDIA confidential-computing attestation, simulated.

A real Blackwell or Hopper GPU in CC mode holds a device key, certified by NVIDIA's root through a certificate
chain, and answers a verifier's nonce with signed evidence (over SPDM): its firmware and driver measurements and
security state. We make the same pieces with ECDSA P-384, like the real ones, and label everything simulated.

    uv run python -m attest.nvsim.make_evidence init     (once: "manufacture" the GPU and publish its references)
"""
import base64
import datetime
import hashlib
import json
import sys
from pathlib import Path

import yaml
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID

from attest.enclave import GOLDEN, OUT

GPU = OUT / "nvsim"            # the simulated GPU's keys and the vendor root certificate (not in Git)
HWMODEL = "GB100 B200 (simulated)"
VBIOS = "97.00.8A.00.01"
DRIVER = "580.95.05"
# What the GPU measures at start-up (simplified): firmware pieces, each a SHA-384 digest
FIRMWARE = {"0": "vbios " + VBIOS, "1": "gsp-firmware 580.95.05", "2": "fsp-firmware 2026.11", "3": "cc-config on"}


def digest(text: str) -> str:
    return hashlib.sha384(text.encode()).hexdigest()


def measurements(changed: str | None = None) -> dict[str, str]:
    values = {index: digest(text) for index, text in FIRMWARE.items()}
    if changed:
        values[changed] = digest("modified firmware")  # someone flashed something else
    return values


def _name(cn: str) -> x509.Name:
    return x509.Name([x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Simulated NVIDIA"),
                      x509.NameAttribute(NameOID.COMMON_NAME, cn)])


def _cert(subject: str, key, issuer: str, issuer_key, ca: bool) -> x509.Certificate:
    now = datetime.datetime.now(datetime.timezone.utc)
    return (x509.CertificateBuilder().subject_name(_name(subject)).issuer_name(_name(issuer))
            .public_key(key.public_key()).serial_number(x509.random_serial_number())
            .not_valid_before(now).not_valid_after(now + datetime.timedelta(days=3650))
            .add_extension(x509.BasicConstraints(ca=ca, path_length=None), critical=True)
            .sign(issuer_key, hashes.SHA384()))


def init() -> None:
    """Make the vendor root and the GPU's device key, and publish the reference values (the 'RIMs')."""
    GPU.mkdir(parents=True, exist_ok=True)
    root_key, device_key = ec.generate_private_key(ec.SECP384R1()), ec.generate_private_key(ec.SECP384R1())
    root = _cert("Simulated NVIDIA Root CA", root_key, "Simulated NVIDIA Root CA", root_key, ca=True)
    device = _cert(f"{HWMODEL} device", device_key, "Simulated NVIDIA Root CA", root_key, ca=False)
    (GPU / "root.crt").write_bytes(root.public_bytes(serialization.Encoding.PEM))
    (GPU / "device.crt").write_bytes(device.public_bytes(serialization.Encoding.PEM))
    (GPU / "device-key.der").write_bytes(device_key.private_bytes(
        serialization.Encoding.DER, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
    (GPU / "device-key.der").chmod(0o600)
    golden = yaml.safe_load(GOLDEN.read_text(encoding="utf-8")) or {}
    golden["gpu"] = {"hwmodel": HWMODEL, "measurements": measurements()}
    GOLDEN.write_text(yaml.safe_dump(golden, sort_keys=False), encoding="utf-8")
    print(f"simulated GPU made: {HWMODEL}; root certificate {GPU / 'root.crt'}")
    print(f"reference measurements for {len(FIRMWARE)} firmware pieces written to {GOLDEN.name}")


def evidence(nonce: str, debug: bool = False, changed: str | None = None, gpu: Path = GPU) -> dict:
    """What the GPU returns for a nonce: signed claims plus its certificate."""
    body = {"hwmodel": HWMODEL, "cc_mode": "devtools" if debug else "on", "nonce": nonce,
            "secboot": True, "dbgstat": "enabled" if debug else "disabled",
            "vbios_version": VBIOS, "driver_version": DRIVER,
            "measurements": measurements(changed), "x-halcyon-sim": True}
    key = serialization.load_der_private_key((gpu / "device-key.der").read_bytes(), password=None)
    signature = key.sign(json.dumps(body, sort_keys=True).encode(), ec.ECDSA(hashes.SHA384()))
    return {"evidence": body, "signature": base64.b64encode(signature).decode(),
            "certificate": (gpu / "device.crt").read_text()}


if __name__ == "__main__":
    if sys.argv[1:] != ["init"]:
        sys.exit("usage: python -m attest.nvsim.make_evidence init")
    init()
