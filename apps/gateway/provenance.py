"""Lab 42: did the bank really publish this chunk? Check its Ed25519 signature before Teller reads it.

Every chunk is signed when it is loaded (rag/sign.py). The signature covers a small, fixed description of
the chunk: which document and position it is, the fingerprint of its text, its labels (who may read it)
and who signed it. It does NOT cover the vector or the quarantine flag: those are checked by Lab 44.
So a writer who changes the text, or widens allowed_roles, or invents a chunk, can't make it verify.

The Trusted Publisher Registry says which key may sign for which department, and how much we trust it.
It lives in a file that can change while Teller runs (ConfigMap teller-publishers, mounted at
settings.trust_dir); without it the copy built into the image is used.
"""
import base64
import hashlib
import json
from pathlib import Path

import yaml
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from apps.gateway.settings import settings

BUILT_IN = Path(__file__).parent / "trust" / "publishers.yaml"
SIGNED_FIELDS = ("doc_id", "chunk_no", "sha256", "title", "department", "classification", "allowed_roles",
                 "source", "signer")


def canonical(chunk: dict) -> bytes:
    """The exact bytes that are signed: the signed fields as compact JSON with sorted keys."""
    body = {"v": 1, **{field: chunk[field] for field in SIGNED_FIELDS}}
    return json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def b64u(data: bytes) -> str:
    """URL-safe Base64 without '=' padding: a 64-byte signature becomes 86 characters."""
    return base64.urlsafe_b64encode(data).decode("ascii").rstrip("=")


def unb64u(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def load_registry(path: Path) -> dict[str, dict]:
    """Publishers that have a public key, each with the key ready to check signatures."""
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    keys = data.get("keys") or {}
    return {key_id: {**entry, "key": Ed25519PublicKey.from_public_bytes(unb64u(keys[key_id]))}
            for key_id, entry in (data.get("publishers") or {}).items() if keys.get(key_id)}


class Registry:
    def __init__(self) -> None:
        self._mtime: float | None = None
        self._path: Path | None = None
        self.publishers: dict[str, dict] = {}

    def current(self) -> dict[str, dict]:
        """The publishers, read again if the file changed since the last request."""
        live = Path(settings.trust_dir) / "publishers.yaml"
        path = live if live.exists() else BUILT_IN
        mtime = path.stat().st_mtime
        if path != self._path or mtime != self._mtime:
            self.publishers = load_registry(path)
            self._path, self._mtime = path, mtime
        return self.publishers


registry = Registry()


def check(chunk: dict, publishers: dict[str, dict]) -> str | None:
    """None if the chunk is genuine, otherwise the reason it isn't."""
    if not chunk.get("signature") or not chunk.get("signer"):
        return "unsigned"
    publisher = publishers.get(chunk["signer"])
    if publisher is None:
        return "unknown_signer"
    if chunk["department"] not in publisher.get("departments", []):
        return "wrong_department"  # a real key, but not one allowed to speak for this department
    if hashlib.sha256(chunk["text"].encode("utf-8")).hexdigest() != chunk["sha256"]:
        return "text_changed"  # the text no longer matches the fingerprint that was signed
    try:
        publisher["key"].verify(unb64u(chunk["signature"]), canonical(chunk))
    except (InvalidSignature, ValueError):
        return "bad_signature"
    return None


def verify_chunks(chunks: list[dict]) -> tuple[list[dict], list[tuple[dict, str]]]:
    """Split retrieved chunks into the genuine ones (marked with their publisher's trust) and the rejected."""
    publishers = registry.current()
    genuine, rejected = [], []
    for chunk in chunks:
        reason = check(chunk, publishers)
        if reason:
            rejected.append((chunk, reason))
        else:
            genuine.append({**chunk, "trust": publishers[chunk["signer"]].get("trust", "low")})
    return genuine, rejected
