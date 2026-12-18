"""Lab 84: envelope encryption for model weights, with the key released only to an attested node.

  data key (DEK)  a fresh AES-256 key per model; encrypts the weights (AES-GCM)
  key-encryption key (KEK)  wraps the DEK (AES key wrap, RFC 3394); never leaves the key owner
                  (a file in ~/.halcyon/keys today, moved into a hardware security module in Lab 87:
                  once the file is gone, the HSM's weights-kek wraps and unwraps with AES-GCM instead)

The cluster only ever stores ciphertext (ConfigMap teller-risk-model). The DEK reaches the gateway as Secret
teller-risk-dek, and only after the Lab 83 gate says this node attested "affirming" in the last five minutes.
The gateway decrypts in memory (apps/gateway/risk.py); the plain weights are never written to disk.

    uv run python -m attest.weights kek | encrypt <name> | release <name> | revoke
"""
import secrets
import subprocess
import sys

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.keywrap import aes_key_unwrap, aes_key_wrap

from attest.enclave import KEYS, OUT
from attest.gate import GateClosed, require_fresh_result

KEK = KEYS / "weights-kek.bin"
STORE = OUT / "weights"   # ciphertext and wrapped DEKs (not in Git)
MODELS = "privacy/models"


def aad(name: str) -> bytes:
    return b"halcyon-model:" + name.encode()  # the ciphertext only opens as *this* model


def make_kek() -> None:
    KEYS.mkdir(parents=True, exist_ok=True)
    if not KEK.exists():
        KEK.write_bytes(AESGCM.generate_key(bit_length=256))
        KEK.chmod(0o600)
    print(f"key-encryption key ready: {KEK}")


def wrap(dek: bytes) -> bytes:
    if KEK.exists():
        return aes_key_wrap(KEK.read_bytes(), dek)
    from attest import hsm  # Lab 87: the KEK lives in the HSM; we only see the wrapped result
    return hsm.wrap_dek(dek)


def unwrap(wrapped: bytes) -> bytes:
    if KEK.exists():
        return aes_key_unwrap(KEK.read_bytes(), wrapped)
    from attest import hsm
    return hsm.unwrap_dek(wrapped)


def encrypt(name: str) -> None:
    plain = open(f"{MODELS}/{name}.npz", "rb").read()
    dek, nonce = AESGCM.generate_key(bit_length=256), secrets.token_bytes(12)
    STORE.mkdir(parents=True, exist_ok=True)
    (STORE / f"{name}.npz.enc").write_bytes(nonce + AESGCM(dek).encrypt(nonce, plain, aad(name)))
    (STORE / f"{name}.dek.wrapped").write_bytes(wrap(dek))
    print(f"{name}: {len(plain)} bytes -> {STORE / (name + '.npz.enc')} (AES-256-GCM), DEK wrapped by the KEK")


def release(name: str) -> None:
    try:
        claims = require_fresh_result()
    except GateClosed as exc:
        sys.exit(f"not releasing the key for {name}: {exc}")
    dek = unwrap((STORE / f"{name}.dek.wrapped").read_bytes())
    manifest = subprocess.run(
        ["kubectl", "-n", "teller", "create", "secret", "generic", "teller-risk-dek", "--from-file=dek=/dev/stdin",
         "--dry-run=client", "-o", "yaml"], input=dek, capture_output=True, check=True).stdout
    subprocess.run(["kubectl", "apply", "-f", "-"], input=manifest, check=True, capture_output=True)
    print(f"released the key for {name} to Secret teller-risk-dek ({claims['sub']} attested {claims['status']})")


def revoke() -> None:
    subprocess.run(["kubectl", "-n", "teller", "delete", "secret", "teller-risk-dek", "--ignore-not-found"],
                   check=True)
    print("key withdrawn: the gateway can't open the model after its next restart")


def main() -> None:
    action = sys.argv[1] if len(sys.argv) > 1 else ""
    name = sys.argv[2] if len(sys.argv) > 2 else "risk-dp-v1"
    actions = {"kek": make_kek, "encrypt": lambda: encrypt(name), "release": lambda: release(name), "revoke": revoke}
    if action not in actions:
        sys.exit("usage: python -m attest.weights kek | encrypt <name> | release <name> | revoke")
    actions[action]()


if __name__ == "__main__":
    main()
