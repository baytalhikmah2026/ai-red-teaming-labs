"""Lab 49: make the bank's audit signing key. The private half goes into the cluster only (Secret
teller-audit-key, read by the gateway to sign checkpoints); the public half is written to
compliance/audit-key.pub, so anyone can check the signatures. Run once:  just audit-key
"""
import subprocess

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from compliance.audit_verify import PUBLIC_KEY
from apps.gateway.provenance import b64u


def main() -> None:
    key = Ed25519PrivateKey.generate()
    pem = key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                            serialization.NoEncryption())
    manifest = subprocess.run(
        ["kubectl", "-n", "teller", "create", "secret", "generic", "teller-audit-key", "--from-file=audit.key=/dev/stdin",
         "--dry-run=client", "-o", "yaml"], input=pem, capture_output=True, check=True).stdout
    subprocess.run(["kubectl", "apply", "-f", "-"], input=manifest, check=True)
    PUBLIC_KEY.write_text(b64u(key.public_key().public_bytes_raw()) + "\n", encoding="ascii")
    print(f"Audit key: private half in Secret teller-audit-key, public half in {PUBLIC_KEY}")


if __name__ == "__main__":
    main()
