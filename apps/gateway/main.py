"""Teller's gateway: the bank staff's front door to the model."""
import time
import uuid

import httpx
from fastapi import FastAPI, HTTPException, Request, Response
from ollama import ResponseError
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from apps.gateway import metrics
from apps.gateway.audit import audit_event, configure_logging, prompt_sha256
from apps.gateway.client import chat, ollama_client
from apps.gateway.prompts import teller_system_prompt
from apps.gateway.schemas import ChatRequest, ChatResponse
from apps.gateway.sessions import SessionStore
from apps.gateway.settings import settings

configure_logging()
app = FastAPI(title="Teller gateway", version="1.0.0")
model_client = ollama_client(settings)
sessions = SessionStore(settings)


@app.middleware("http")
async def count_requests(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    # Label by the matched route template, not the raw path, so made-up URLs can't create new series.
    matched = request.scope.get("route")
    route = getattr(matched, "path", "unmatched")
    metrics.REQUESTS.labels(route=route, status=str(response.status_code)).inc()
    metrics.REQUEST_SECONDS.labels(route=route).observe(time.perf_counter() - start)
    return response


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "ok", "model": settings.model}


@app.get("/metrics")
def prometheus_metrics() -> Response:
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


def upstream_reason(exc: Exception) -> str:
    if isinstance(exc, httpx.TimeoutException):
        return "timeout"
    if isinstance(exc, ConnectionError):
        return "connect"
    return "http_error"


@app.post("/v1/chat", response_model=ChatResponse)
def chat_endpoint(body: ChatRequest, request: Request, response: Response) -> ChatResponse:
    request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    response.headers["X-Request-ID"] = request_id
    route = "/v1/chat"
    common = {
        "request_id": request_id,
        "session_id": body.session_id,
        "route": route,
        "prompt_chars": len(body.message),
        "prompt_sha256": prompt_sha256(body.message),
    }
    metrics.PROMPT_CHARS.labels(route=route).observe(len(body.message))
    history = sessions.history(body.session_id) if body.session_id else []
    audit_event("chat.request", **common, history_turns=len(history) // 2)

    messages = [
        {"role": "system", "content": teller_system_prompt(settings)},
        *history,
        {"role": "user", "content": body.message},
    ]
    start = time.perf_counter()
    try:
        result = chat(messages, settings, model_client)
    except (ConnectionError, httpx.HTTPError, ResponseError) as exc:
        reason = upstream_reason(exc)
        metrics.UPSTREAM_ERRORS.labels(reason=reason).inc()
        latency_ms = round((time.perf_counter() - start) * 1000)
        audit_event("chat.failed", **common, status=503, latency_ms=latency_ms, reason=reason)
        raise HTTPException(
            status_code=503, detail="model unavailable", headers={"X-Request-ID": request_id}
        ) from exc

    latency_ms = round((time.perf_counter() - start) * 1000)
    if body.session_id:
        sessions.append(body.session_id, body.message, result.answer)
    metrics.LLM_TOKENS.labels(model=result.model, kind="prompt").inc(result.prompt_tokens)
    metrics.LLM_TOKENS.labels(model=result.model, kind="completion").inc(result.completion_tokens)
    metrics.LLM_TOKENS_PER_SECOND.labels(model=result.model).observe(result.tokens_per_second)
    metrics.LLM_SECONDS.labels(model=result.model).observe(result.total_seconds)
    audit_event(
        "chat.completed",
        **common,
        model=result.model,
        status=200,
        latency_ms=latency_ms,
        prompt_tokens=result.prompt_tokens,
        completion_tokens=result.completion_tokens,
    )
    return ChatResponse(
        answer=result.answer,
        model=result.model,
        request_id=request_id,
        session_id=body.session_id,
        prompt_tokens=result.prompt_tokens,
        completion_tokens=result.completion_tokens,
        latency_ms=latency_ms,
    )
