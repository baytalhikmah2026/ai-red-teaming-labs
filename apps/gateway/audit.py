"""Audit records: one JSON line per event on stdout, collected into Loki.

Schema 2 (Lab 49), fields always present: ts, level, event, stream="audit", schema=2, service,
request_id, session_id, user, route, model, status, decision, latency_ms, prompt_chars,
prompt_sha256, prompt_tokens, completion_tokens, and the chain fields chain, seq, prev_hash, hash.
The prompt text itself is never logged.

Lab 49: the records form a hash chain. Each record's hash covers the record itself AND the previous
record's hash, so deleting, reordering or editing any line breaks every hash after it. A chain starts
when the gateway starts (chain = pod name + start time). Every CHECKPOINT_EVERY records, and at the
start, an "audit.checkpoint" record carries an Ed25519 signature of the latest hash, made with a key
that never lives next to the logs (Secret teller-audit-key). Someone who rewrites the whole log can
recompute hashes, but can't forge that signature.
"""
import base64
import hashlib
import json
import logging
import socket
import threading
from datetime import UTC, datetime
from pathlib import Path

import structlog
from cryptography.hazmat.primitives import serialization

from apps.gateway.settings import settings

AUDIT_SCHEMA = 2
CHECKPOINT_EVERY = 20
GENESIS = "0" * 64  # the "previous hash" of a chain's first record
NOT_HASHED = ("hash", "level")  # the hash can't cover itself; the log level is added after hashing


def now_iso() -> str:
    return datetime.now(UTC).isoformat()


def add_ts(_, __, event_dict: dict) -> dict:
    event_dict.setdefault("ts", now_iso())  # audit records bring their own (hashed) time; others get one here
    return event_dict


def configure_logging() -> None:
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            add_ts,
            structlog.processors.dict_tracebacks,
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(
            getattr(logging, settings.log_level.upper(), logging.INFO)
        ),
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )


def prompt_sha256(text: str) -> str:
    """A fingerprint of the prompt: the same prompt always gives the same value."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def canonical(record: dict) -> bytes:
    """The exact bytes that are hashed: every field except hash and level, as sorted, compact JSON."""
    body = {k: v for k, v in record.items() if k not in NOT_HASHED}
    return json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str).encode("utf-8")


def chain_hash(prev_hash: str, record: dict) -> str:
    return hashlib.sha256(prev_hash.encode("ascii") + canonical(record)).hexdigest()


class Chain:
    def __init__(self) -> None:
        self.id = f"{socket.gethostname()}-{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}"
        self.seq = 0
        self.prev = GENESIS
        self.lock = threading.Lock()  # one record at a time, even from worker threads
        self._key = None
        self._key_loaded = False

    def key(self):
        if not self._key_loaded:
            path = Path(settings.audit_key_path)
            self._key = serialization.load_pem_private_key(path.read_bytes(), None) if path.exists() else None
            self._key_loaded = True
        return self._key

    def link(self, record: dict) -> dict:
        """Number the record, tie it to the one before, and hash it. Call with the lock held."""
        self.seq += 1
        record.update(chain=self.id, seq=self.seq, prev_hash=self.prev)
        record["hash"] = self.prev = chain_hash(self.prev, record)
        return record


chain = Chain()


def _emit(event: str, record: dict) -> None:
    structlog.get_logger().info(event, **record)


def _checkpoint() -> None:
    """A signed statement: "up to here, the chain's latest hash is ...". Call with the lock held."""
    key = chain.key()
    if key is None:
        return
    record = {"event": "audit.checkpoint", "ts": now_iso(), "stream": "audit", "schema": AUDIT_SCHEMA,
              "service": settings.service_name, "covers_seq": chain.seq, "covers_hash": chain.prev,
              "signature": base64.urlsafe_b64encode(key.sign(chain.prev.encode("ascii"))).decode().rstrip("=")}
    chain.link(record)
    _emit(record.pop("event"), record)


def audit_event(event: str, **fields) -> None:
    record = {
        "event": event,
        "ts": now_iso(),
        "stream": "audit",
        "schema": AUDIT_SCHEMA,
        "service": settings.service_name,
        "request_id": None,
        "session_id": None,
        "user": "anonymous",
        "route": None,
        "model": settings.model,
        "status": None,
        "decision": "allowed",
        "latency_ms": None,
        "prompt_chars": None,
        "prompt_sha256": None,
        "prompt_tokens": None,
        "completion_tokens": None,
    }
    record.update(fields)
    with chain.lock:
        if chain.seq == 0:
            _checkpoint()  # the chain's first line is a signed start, so a missing beginning shows too
        chain.link(record)
        _emit(record.pop("event"), record)
        if chain.seq % CHECKPOINT_EVERY == 0:
            _checkpoint()
