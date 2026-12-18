"""Lab 87: Halcyon's hardware security module (SoftHSM2 standing in for a real one), through PKCS#11.

A key made in, or imported into, the HSM can be *used* but never read back: we ask the HSM to sign or decrypt,
and only the result comes out. Two kinds live in the "halcyon" token:
  Ed25519 keys  the six publisher keys (Lab 42) and the approver key (Lab 65), imported with their old ids
  weights-kek   the AES-256 key-encryption key for model data keys (Lab 84), born inside the HSM

    uv run python -m attest.hsm list | kek
"""
import os
import sys
from pathlib import Path

import pkcs11
from pkcs11 import Attribute, KeyType, Mechanism, ObjectClass
from pkcs11.mechanisms import GCMParams

MODULE = os.environ.get("HALCYON_PKCS11_MODULE", "/usr/lib/softhsm/libsofthsm2.so")
TOKEN = "halcyon"
PIN_FILE = Path.home() / ".halcyon" / "hsm" / "user.pin"
KEK_LABEL = "weights-kek"
DEK_AAD = b"halcyon-dek"


def session(rw: bool = False):
    token = pkcs11.lib(MODULE).get_token(token_label=TOKEN)
    return token.open(user_pin=PIN_FILE.read_text().strip(), rw=rw)


def has_key(label: str) -> bool:
    """Is this private key in the HSM? False on a machine with no HSM set up (yet)."""
    try:
        with session() as s:
            return len(list(s.get_objects({Attribute.LABEL: label, Attribute.CLASS: ObjectClass.PRIVATE_KEY}))) > 0
    except (OSError, RuntimeError, pkcs11.PKCS11Error):
        return False


class HsmKey:
    """An Ed25519 private key that stays inside the HSM. It signs like cryptography's key; nothing else."""

    def __init__(self, label: str) -> None:
        self.label = label

    def sign(self, data: bytes) -> bytes:
        with session() as s:
            key = s.get_key(object_class=ObjectClass.PRIVATE_KEY, label=self.label)
            return key.sign(data, mechanism=Mechanism.EDDSA)


def make_kek() -> None:
    with session(rw=True) as s:
        if list(s.get_objects({Attribute.LABEL: KEK_LABEL})):
            print(f"{KEK_LABEL} already in the HSM")
            return
        s.generate_key(KeyType.AES, 256, label=KEK_LABEL, store=True,
                       template={Attribute.EXTRACTABLE: False, Attribute.SENSITIVE: True})
    print(f"{KEK_LABEL}: AES-256, made inside the HSM, can't be exported")


def wrap_dek(dek: bytes) -> bytes:
    with session() as s:
        nonce = s.generate_random(96)  # 96 bits
        kek = s.get_key(object_class=ObjectClass.SECRET_KEY, label=KEK_LABEL)
        return nonce + kek.encrypt(dek, mechanism=Mechanism.AES_GCM, mechanism_param=GCMParams(nonce, DEK_AAD, 128))


def unwrap_dek(wrapped: bytes) -> bytes:
    with session() as s:
        kek = s.get_key(object_class=ObjectClass.SECRET_KEY, label=KEK_LABEL)
        return kek.decrypt(wrapped[12:], mechanism=Mechanism.AES_GCM,
                           mechanism_param=GCMParams(wrapped[:12], DEK_AAD, 128))


def list_keys() -> None:
    with session() as s:
        for obj in sorted(s.get_objects({Attribute.TOKEN: True}), key=lambda o: o.label):
            if obj.object_class == ObjectClass.PUBLIC_KEY:
                continue
            kind = "Ed25519" if obj.object_class == ObjectClass.PRIVATE_KEY else "AES-256"
            print(f"  {obj.label:20} {kind:8} extractable={obj[Attribute.EXTRACTABLE]}  "
                  f"sensitive={obj[Attribute.SENSITIVE]}")


if __name__ == "__main__":
    if sys.argv[1:] == ["kek"]:
        make_kek()
    else:
        list_keys()
