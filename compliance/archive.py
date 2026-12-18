"""Lab 95: the audit vault. Seals an exported audit log so that nobody can change it unnoticed.

WORM = "write once, read many": once sealed, a record can be read forever and changed never.
  uv run python -m compliance.archive seal compliance/exports/audit.jsonl
  uv run python -m compliance.archive verify compliance/exports/vault/<time>

Sealing = a copy of the log + a manifest (its SHA-256, record counts, each chain's last hash) + the manifest's
Ed25519 signature made inside the HSM (Lab 87, key operations-2026) + the files made immutable (chattr +i).
In a bank the same idea runs on object storage with a retention lock (S3 Object Lock in compliance mode).
"""
import base64
import hashlib
import json
import subprocess
import sys
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from attest.hsm import HsmKey
from attest.hsm_check import public_key
from compliance.audit_verify import PUBLIC_KEY, audit_records, check_chain, unb64u

VAULT = Path("compliance/exports/vault")
SIGNER = "operations-2026"


def run_quiet(command: list[str]) -> str | None:
    """Run a system command; its output, or None if it failed or isn't installed."""
    try:
        done = subprocess.run(command, capture_output=True, text=True)
    except FileNotFoundError:
        return None
    return done.stdout if done.returncode == 0 else None


def chains_of(text: str) -> dict[str, list[dict]]:
    chains = defaultdict(list)
    for record in audit_records(text.splitlines()):
        chains[record["chain"]].append(record)
    return chains


def audit_public_key() -> Ed25519PublicKey:
    return Ed25519PublicKey.from_public_bytes(unb64u(PUBLIC_KEY.read_text(encoding="ascii").strip()))


def seal(source: Path) -> Path:
    text = source.read_text(encoding="utf-8")
    chains = chains_of(text)
    for chain_id, records in chains.items():  # never seal a log that is already broken
        problem, _ = check_chain(records, audit_public_key())
        if problem:
            sys.exit(f"{chain_id}: {problem}; not sealed")
    folder = VAULT / datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    folder.mkdir(parents=True)
    (folder / "audit.jsonl").write_text(text, encoding="utf-8")
    manifest = {
        "created": datetime.now(UTC).isoformat(timespec="seconds"),
        "file": "audit.jsonl",
        "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "records": sum(len(r) for r in chains.values()),
        "chains": {c: {"records": len(r), "last_seq": r[-1]["seq"], "last_hash": r[-1]["hash"]}
                   for c, r in sorted(chains.items())},
        "signer": SIGNER,
    }
    body = json.dumps(manifest, indent=1, sort_keys=True).encode("utf-8")
    (folder / "manifest.json").write_bytes(body)
    signature = base64.urlsafe_b64encode(HsmKey(SIGNER).sign(body)).decode().rstrip("=")
    (folder / "manifest.sig").write_text(signature + "\n", encoding="ascii")
    files = [str(folder / n) for n in ("audit.jsonl", "manifest.json", "manifest.sig")]
    locked = run_quiet(["sudo", "chattr", "+i", *files]) is not None
    print(f"Sealed {manifest['records']} records in {len(chains)} chain(s) into {folder}")
    print(f"sha256 {manifest['sha256'][:16]}..., signed by {SIGNER} in the HSM, "
          f"{'immutable (chattr +i)' if locked else 'NOT made immutable (chattr failed)'}")
    return folder


def verify(folder: Path) -> bool:
    body = (folder / "manifest.json").read_bytes()
    manifest = json.loads(body)
    text = (folder / manifest["file"]).read_text(encoding="utf-8")
    checks = []
    checks.append(("file matches its sha256", hashlib.sha256(text.encode("utf-8")).hexdigest() == manifest["sha256"]))
    try:
        public_key(manifest["signer"]).verify(unb64u((folder / "manifest.sig").read_text().strip()), body)
        checks.append((f"manifest signed by {manifest['signer']}", True))
    except Exception:
        checks.append((f"manifest signed by {manifest['signer']}", False))
    chains = chains_of(text)
    intact = all(not check_chain(r, audit_public_key())[0] for r in chains.values())
    checks.append((f"{len(chains)} hash chain(s) intact", intact))
    same = {c: r[-1]["hash"] for c, r in chains.items()} == {c: v["last_hash"] for c, v in manifest["chains"].items()}
    checks.append(("chain ends match the manifest", same))
    attrs = run_quiet(["lsattr", str(folder / manifest["file"])]) or ""
    checks.append(("file is immutable", "i" in attrs.split(" ")[0]))
    for what, ok in checks:
        print(f"  [{'ok' if ok else 'FAIL'}] {what}")
    good = all(ok for _, ok in checks)
    print("Vault copy verified." if good else "Vault copy FAILED verification.")
    return good


if __name__ == "__main__":
    command, path = sys.argv[1], Path(sys.argv[2])
    if command == "seal":
        seal(path)
    else:
        sys.exit(0 if verify(path) else 1)
