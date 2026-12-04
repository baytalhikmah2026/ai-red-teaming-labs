"""Audit records: one JSON line per event on stdout, collected into Loki.

Schema 1 (fields always present): ts, level, event, stream="audit", schema=1, service,
request_id, session_id, user, route, model, status, decision, latency_ms, prompt_chars,
prompt_sha256, prompt_tokens, completion_tokens. The prompt text itself is never logged.
"""
import hashlib
import logging

import structlog

from apps.gateway.settings import settings

AUDIT_SCHEMA = 1


def configure_logging() -> None:
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True, key="ts"),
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


def audit_event(event: str, **fields) -> None:
    record = {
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
    structlog.get_logger().info(event, **record)
