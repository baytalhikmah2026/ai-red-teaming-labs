"""Lab 49: check Teller's audit hash chain, record by record (DORA: logs must be protected against tampering).

For every chain (one per gateway start) it checks that the numbers run 1, 2, 3 ... without a gap, that
each record names the previous record's hash, that each record's own hash is right, and that every
checkpoint's signature was made by the bank's audit key. It reports each chain as intact, or the first
record where it breaks.

    kubectl -n teller logs deploy/teller-gateway | uv run python -m compliance.audit_verify
    uv run python -m compliance.audit_verify --file compliance/exports/audit.jsonl
    uv run python -m compliance.audit_verify --loki http://127.0.0.1:3100 --hours 24
"""
import argparse
import base64
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

import httpx
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from apps.gateway.audit import GENESIS, chain_hash

PUBLIC_KEY = Path("compliance/audit-key.pub")
LOGQL = '{namespace="teller", container="gateway"} | json | stream="audit"'  # Lab 8's query
PAGE = 5000


def audit_records(lines) -> list[dict]:
    records = []
    for line in lines:
        try:
            record = json.loads(line)
        except json.JSONDecodeError:
            continue  # not an audit line (startup messages, warnings)
        if isinstance(record, dict) and record.get("stream") == "audit" and record.get("schema") == 2:
            records.append(record)
    return records


def lines_from_loki(url: str, hours: float) -> list[str]:
    """Every matching log line in the time window, oldest first, a page at a time."""
    end, start, lines = time.time_ns(), time.time_ns() - int(hours * 3600e9), []
    with httpx.Client(timeout=30) as client:
        while True:
            reply = client.get(f"{url}/loki/api/v1/query_range", params={
                "query": LOGQL, "start": start, "end": end, "limit": PAGE, "direction": "forward"})
            reply.raise_for_status()
            values = sorted(v for s in reply.json()["data"]["result"] for v in s["values"])
            lines += [line for _, line in values]
            if len(values) < PAGE:
                return lines
            start = int(values[-1][0]) + 1


def unb64u(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def check_chain(records: list[dict], public: Ed25519PublicKey | None) -> tuple[str, int]:
    """'' if the chain is intact, otherwise the first problem; and the number of good checkpoints."""
    expected_prev, signed = GENESIS, 0
    for n, record in enumerate(sorted(records, key=lambda r: r["seq"]), start=1):
        seq = record["seq"]
        if seq != n:
            return f"record {n} is missing (next one found is {seq})", signed
        if record["prev_hash"] != expected_prev:
            return f"seq {seq}: does not follow the record before it", signed
        if chain_hash(record["prev_hash"], record) != record["hash"]:
            return f"seq {seq}: the record was changed after it was written", signed
        if record["event"] == "audit.checkpoint":
            if public is None:
                return f"seq {seq}: a checkpoint, but no public key in {PUBLIC_KEY} to check it", signed
            try:
                public.verify(unb64u(record["signature"]), record["covers_hash"].encode("ascii"))
            except (InvalidSignature, ValueError):
                return f"seq {seq}: checkpoint signature is not the bank's", signed
            if record["covers_hash"] != record["prev_hash"]:
                return f"seq {seq}: checkpoint covers a different hash", signed
            signed += 1
        expected_prev = record["hash"]
    return "", signed


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify Teller's audit hash chains.")
    parser.add_argument("--file", type=Path, help="a saved log (one JSON line per record)")
    parser.add_argument("--loki", help="read from Loki at this address, e.g. http://127.0.0.1:3100")
    parser.add_argument("--hours", type=float, default=24, help="how far back to read from Loki")
    args = parser.parse_args()
    if args.loki:
        lines = lines_from_loki(args.loki, args.hours)
    elif args.file:
        lines = args.file.read_text(encoding="utf-8").splitlines()
    else:
        lines = sys.stdin.read().splitlines()
    public = (Ed25519PublicKey.from_public_bytes(unb64u(PUBLIC_KEY.read_text(encoding="ascii").strip()))
              if PUBLIC_KEY.exists() else None)
    chains: dict[str, list[dict]] = defaultdict(list)
    for record in audit_records(lines):
        chains[record["chain"]].append(record)
    broken = 0
    for chain_id, records in chains.items():
        problem, signed = check_chain(records, public)
        status = f"BROKEN: {problem}" if problem else "intact"
        broken += bool(problem)
        print(f"{chain_id}: {len(records)} records, {signed} signed checkpoints, {status}")
    print(f"{len(chains)} chain(s), {broken} broken")
    sys.exit(1 if broken else 0)


if __name__ == "__main__":
    main()
