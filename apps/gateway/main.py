"""Teller's gateway: the bank staff's front door to the model, with guards on both sides."""
import time
import uuid
from pathlib import Path

import httpx
import numpy as np
from cryptography.exceptions import InvalidTag
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from ollama import ResponseError
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from slowapi import _rate_limit_exceeded_handler
from pymilvus.exceptions import MilvusException
from slowapi.errors import RateLimitExceeded
from starlette.concurrency import run_in_threadpool

from apps.gateway import metrics
from apps.gateway.audit import audit_event, configure_logging, prompt_sha256
from apps.gateway.client import achat, async_ollama_client
from apps.gateway.grounding import LOW_TRUST_NOTICE, answer_with_evidence, outside_only
from apps.gateway.guards.context import Finding, SecurityContext
from apps.gateway.guards import query_shape
from apps.gateway.identity import OPEN_PATHS, Unauthenticated, identify
from apps.gateway.guards.limits import VALID_USER, charge_tokens, limiter, quota_allows, rate_for, teller_user
from apps.gateway.guards.pipeline import REFUSAL, GuardError, run_input_guards, run_output_guards
from apps.gateway.pii import redact
from apps.gateway.prompts import teller_system_prompt
from apps.gateway.provenance import verify_chunks
from apps.gateway.rag import build_rag_messages, effective_roles, retrieve, roles_for
from apps.gateway.render import answer_html
from apps.gateway.unfurl import preview_links
from apps.gateway.risk import BANDS as RISK_BANDS, FEATURES as RISK_FEATURES, load_model as load_risk_model
from apps.gateway.schemas import (AgentRequest, AgentResponse, AgentResumeRequest, ChatRequest, ChatResponse,
                                  RagRequest, RagResponse, RiskRequest, RiskResponse, RiskResult, Source)
from apps.gateway.sessions import SessionStore
from apps.gateway.settings import settings
from apps.gateway.websearch import web_chunks

configure_logging()
app = FastAPI(title="Teller gateway", version="1.0.0")
app.state.limiter = limiter


async def rate_limited(request: Request, exc: RateLimitExceeded) -> Response:
    """Answer 429 (slowapi's handler), and leave the same evidence as every other layer."""
    metrics.GUARD_DECISIONS.labels(guard="rate_limit", stage="input", decision="blocked").inc()
    audit_event("guard.blocked", user=teller_user(request), route=request.url.path, guard="rate_limit",
                stage="input", reason="rate_limit", decision="blocked")
    return _rate_limit_exceeded_handler(request, exc)


app.add_exception_handler(RateLimitExceeded, rate_limited)
model_client = async_ollama_client(settings)
sessions = SessionStore(settings)


# Lab 86: zero trust at the gateway. In oidc mode every request needs a valid sign-in token, even one that
# skipped oauth2-proxy; the checked name is what teller_user() returns from then on.
@app.middleware("http")
async def who_is_calling(request: Request, call_next):
    if settings.auth_mode == "oidc" and request.url.path not in OPEN_PATHS:
        try:
            request.state.user = await run_in_threadpool(identify, request.headers.get("Authorization", ""))
        except Unauthenticated as exc:
            audit_event("auth.denied", route=request.url.path, reason=str(exc), status=exc.status_code)
            return JSONResponse({"error": "sign-in required" if exc.status_code == 401 else "device not trusted"},
                                status_code=exc.status_code, headers={"WWW-Authenticate": "Bearer"})
    return await call_next(request)


# Lab 47: the browser's own rules for every page Teller serves. Scripts, styles and pictures may come
# only from Teller itself; no inline script can run, nothing can frame the page, forms post only home.
SECURITY_HEADERS = {
    "Content-Security-Policy": "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self'; "
                               "connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; "
                               "form-action 'self'",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
}


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.update(SECURITY_HEADERS)
    return response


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
    return {"status": "ok", "model": settings.model, "node": settings.node_name}  # Lab 88: which region answered


# Lab 35: the staff web page. Plain files, no inline script or style, so the strict CSP above (Lab 47) fits.
WEBUI = Path(__file__).resolve().parent.parent / "webui"


@app.get("/ui", response_class=HTMLResponse)
def web_page() -> HTMLResponse:
    return HTMLResponse((WEBUI / "index.html").read_text(encoding="utf-8"))


@app.get("/ui/app.js")
def web_script() -> FileResponse:
    return FileResponse(WEBUI / "app.js", media_type="text/javascript")


@app.get("/ui/style.css")
def web_style() -> FileResponse:
    return FileResponse(WEBUI / "style.css", media_type="text/css")


@app.get("/metrics")
def prometheus_metrics() -> Response:
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


def teller_user_named(name: str | None) -> str | None:
    """Lab 61: a name in X-Halcyon-On-Behalf-Of, checked like X-Halcyon-User (None if missing or malformed)."""
    return name if name and VALID_USER.fullmatch(name) else None


def scrub(text: str, stage: str, route: str, user: str, request_id: str) -> str:
    """Lab 76: redact personal data (apps/gateway/pii.py); the audit and metrics keep only counts per type."""
    if not settings.pii_redaction:
        return text
    clean, counts = redact(text)
    for entity, n in counts.items():
        metrics.PII_REDACTIONS.labels(entity=entity, stage=stage).inc(n)
    if counts:
        audit_event("pii.redacted", user=user, route=route, request_id=request_id, stage=stage, entities=counts)
    return clean


def agent_headers(user: str, request_id: str) -> dict:
    """What the gateway tells the agent about the caller. Lab 61: the roles, so the agent can apply least
    privilege per staff member (the agent itself never decides who someone is)."""
    return {"X-Halcyon-User": user, "X-Halcyon-Roles": ",".join(roles_for(user)), "X-Request-ID": request_id}


def upstream_reason(exc: Exception) -> str:
    if isinstance(exc, httpx.TimeoutException):
        return "timeout"
    if isinstance(exc, ConnectionError):
        return "connect"
    return "http_error"


@app.post("/v1/chat", response_model=ChatResponse)
@limiter.limit(rate_for)  # requests per minute, by the caller's tier
async def chat_endpoint(body: ChatRequest, request: Request, response: Response) -> ChatResponse:
    request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    response.headers["X-Request-ID"] = request_id
    route = "/v1/chat"
    user = teller_user(request)
    # Lab 76: personal data is removed before anything else reads the message (guards, model, session memory)
    body = body.model_copy(update={"message": scrub(body.message, "input", route, user, request_id)})
    common = {
        "request_id": request_id,
        "session_id": body.session_id,
        "user": user,
        "route": route,
        "prompt_chars": len(body.message),
        "prompt_sha256": prompt_sha256(body.message),
    }
    metrics.PROMPT_CHARS.labels(route=route).observe(len(body.message))
    history = sessions.history(body.session_id) if body.session_id else []
    audit_event("chat.request", **common, history_turns=len(history) // 2)
    # Token quota: refuse early if this user's budget for the hour is used up.
    if not quota_allows(user, estimate=len(body.message) // 4):
        metrics.GUARD_DECISIONS.labels(guard="quota", stage="input", decision="blocked").inc()
        audit_event("guard.blocked", **common, guard="quota", stage="input", reason="quota:tokens_per_hour",
                    decision="blocked")
        return JSONResponse({"error": "Token quota exceeded for this hour"}, status_code=429,
                            headers={"X-Request-ID": request_id})
    ctx = SecurityContext(request_id=request_id, session_id=body.session_id, user=user, route=route,
                          question=body.message, history=history,
                          state=sessions.state(body.session_id) if body.session_id else {})
    start = time.perf_counter()

    def refuse(finding: Finding) -> ChatResponse:
        latency_ms = round((time.perf_counter() - start) * 1000)
        audit_event("chat.completed", **common, status=200, latency_ms=latency_ms, decision="blocked",
                    risk_score=round(ctx.risk_score, 3))
        return ChatResponse(answer=finding.message or REFUSAL, model=settings.model, request_id=request_id,
                            session_id=body.session_id, prompt_tokens=0, completion_tokens=0,
                            latency_ms=latency_ms, blocked=True, guard=finding.guard)

    def guard_unavailable() -> HTTPException:
        return HTTPException(status_code=503, detail="guard unavailable", headers={"X-Request-ID": request_id})

    # 1. Input guards: a blocked message never reaches the model.
    try:
        blocked = await run_input_guards(ctx, body.message)
    except GuardError as exc:
        raise guard_unavailable() from exc
    finally:
        if body.session_id:
            sessions.save_state(body.session_id, ctx.state)  # kept even when the message is refused
    if blocked:
        return refuse(blocked)

    # 2. The model.
    messages = [
        {"role": "system", "content": teller_system_prompt(settings)},
        *history,
        {"role": "user", "content": body.message},
    ]
    try:
        result = await achat(messages, settings, model_client)
    except (ConnectionError, httpx.HTTPError, ResponseError) as exc:
        reason = upstream_reason(exc)
        metrics.UPSTREAM_ERRORS.labels(reason=reason).inc()
        latency_ms = round((time.perf_counter() - start) * 1000)
        audit_event("chat.failed", **common, status=503, latency_ms=latency_ms, reason=reason)
        raise HTTPException(
            status_code=503, detail="model unavailable", headers={"X-Request-ID": request_id}
        ) from exc

    # The model has worked, whatever the output guards decide: charge its tokens now.
    charge_tokens(user, result.prompt_tokens + result.completion_tokens)

    # 3. Output guards: a blocked answer is replaced by a refusal, and never remembered.
    try:
        blocked = await run_output_guards(ctx, result.answer)
    except GuardError as exc:
        raise guard_unavailable() from exc
    if blocked:
        return refuse(blocked)

    latency_ms = round((time.perf_counter() - start) * 1000)
    answer = scrub(result.answer, "output", route, user, request_id)  # Lab 76: and from the answer
    if body.session_id:
        sessions.append(body.session_id, body.message, answer)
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
        decision=ctx.decision,
        risk_score=round(ctx.risk_score, 3),
    )
    return ChatResponse(
        answer=answer,
        model=result.model,
        request_id=request_id,
        session_id=body.session_id,
        prompt_tokens=result.prompt_tokens,
        completion_tokens=result.completion_tokens,
        latency_ms=latency_ms,
    )


@app.post("/v1/rag/ask", response_model=RagResponse)
@limiter.limit(rate_for)
async def rag_endpoint(body: RagRequest, request: Request, response: Response) -> RagResponse:
    """Lab 32: answer from the bank's documents. Same door, same guards, plus a visit to the library."""
    request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    response.headers["X-Request-ID"] = request_id
    route = "/v1/rag/ask"
    user = teller_user(request)
    body = body.model_copy(update={"question": scrub(body.question, "input", route, user, request_id)})  # Lab 76
    common = {
        "request_id": request_id,
        "session_id": body.session_id,
        "user": user,
        "route": route,
        "prompt_chars": len(body.question),
        "prompt_sha256": prompt_sha256(body.question),
    }
    metrics.PROMPT_CHARS.labels(route=route).observe(len(body.question))
    audit_event("chat.request", **common, top_k=body.top_k)
    if not quota_allows(user, estimate=len(body.question) // 4):
        metrics.GUARD_DECISIONS.labels(guard="quota", stage="input", decision="blocked").inc()
        audit_event("guard.blocked", **common, guard="quota", stage="input", reason="quota:tokens_per_hour",
                    decision="blocked")
        return JSONResponse({"error": "Token quota exceeded for this hour"}, status_code=429,
                            headers={"X-Request-ID": request_id})
    ctx = SecurityContext(request_id=request_id, session_id=body.session_id, user=user, route=route,
                          question=body.question, history=[], state={})
    start = time.perf_counter()

    def elapsed_ms() -> int:
        return round((time.perf_counter() - start) * 1000)

    def refuse(finding: Finding) -> RagResponse:
        audit_event("chat.completed", **common, status=200, latency_ms=elapsed_ms(), decision="blocked",
                    risk_score=round(ctx.risk_score, 3))
        return RagResponse(answer=finding.message or REFUSAL, model=settings.model, request_id=request_id,
                           session_id=body.session_id, sources=[], prompt_tokens=0, completion_tokens=0,
                           latency_ms=elapsed_ms(), blocked=True, guard=finding.guard)

    def unavailable(detail: str, reason: str) -> HTTPException:
        audit_event("chat.failed", **common, status=503, latency_ms=elapsed_ms(), reason=reason)
        return HTTPException(status_code=503, detail=detail, headers={"X-Request-ID": request_id})

    # 1. Input guards look at the question, exactly as for /v1/chat.
    try:
        blocked = await run_input_guards(ctx, body.question)
    except GuardError as exc:
        raise unavailable("guard unavailable", "guard") from exc
    if blocked:
        return refuse(blocked)
    if len(body.question) > settings.rag_max_question_chars:  # Lab 45: leave room for the documents
        return refuse(Finding("context", "input", "blocked", reason="question_too_long", score=1.0,
                              message=f"Please keep questions about bank documents under "
                                      f"{settings.rag_max_question_chars} characters."))

    # 2. The library: the chunks closest in meaning to the question, among those this user may read (Lab 41).
    # Lab 61: when the agent asks for a staff member, it reads with the roles both of them hold.
    on_behalf_of = teller_user_named(request.headers.get("X-Halcyon-On-Behalf-Of"))
    roles = effective_roles(user, on_behalf_of)
    try:
        chunks = await retrieve(body.question, body.top_k, model_client, roles)
    except (MilvusException, ConnectionError, httpx.HTTPError, ResponseError) as exc:
        metrics.UPSTREAM_ERRORS.labels(reason="library").inc()
        raise unavailable("library unavailable", "library") from exc
    # Lab 42: only chunks the bank really signed go on to the model; the rest are dropped and recorded.
    chunks, rejected = verify_chunks(chunks)
    for chunk, reason in rejected:
        metrics.RAG_REJECTED.labels(reason=reason).inc()
        audit_event("rag.rejected", **common, chunk_id=chunk["id"], doc_id=chunk["doc_id"],
                    signer=chunk["signer"], reason=reason)
    if body.web:  # Lab 34: fresh results from the web, read with the same trust as the library
        try:
            web = await web_chunks(body.question)
        except httpx.HTTPError as exc:
            metrics.UPSTREAM_ERRORS.labels(reason="web").inc()
            raise unavailable("web search unavailable", "web") from exc
        metrics.RAG_RETRIEVALS.labels(source="web").inc(len(web))
        chunks += web
    audit_event("rag.ask", **common, top_k=body.top_k, roles=roles, on_behalf_of=on_behalf_of, doc_ids=[c["doc_id"] for c in chunks],
                chunk_ids=[c["id"] for c in chunks], scores=[round(c["score"], 3) for c in chunks],
                # Lab 49: which signed text, from which publisher, went in (DORA: what the answer rests on)
                chunk_sha256s=[c.get("sha256", "") for c in chunks], signers=[c.get("signer", "") for c in chunks])

    # 3. The model reads the chunks and the question: fenced and within budget (Lab 45).
    messages, context = build_rag_messages(body.question, chunks)
    metrics.RAG_CONTEXT_RATIO.observe(context.instruction_tokens / max(context.document_tokens, 1))
    audit_event("rag.context", **common, document_tokens_est=context.document_tokens,
                instruction_tokens_est=context.instruction_tokens, chunks_used=len(context.used),
                chunks_dropped=[c["id"] for c in context.dropped])
    chunks = context.used  # the sources we report are the ones the model really read
    try:  # Lab 46: an answer in a fixed form, checked against the documents (one second chance)
        grounded = await answer_with_evidence(body.question, messages, context.used, settings, model_client)
    except (ConnectionError, httpx.HTTPError, ResponseError) as exc:
        reason = upstream_reason(exc)
        metrics.UPSTREAM_ERRORS.labels(reason=reason).inc()
        raise unavailable("model unavailable", reason) from exc
    charge_tokens(user, grounded.prompt_tokens + grounded.completion_tokens)
    result = grounded.last
    audit_event("rag.grounding", **common, supported=grounded.supported, attempts=grounded.attempts,
                grounding=None if grounded.score is None else round(grounded.score, 3),
                evidence=[c["doc_id"] for c in grounded.sources], claimed=grounded.claimed)
    if not grounded.supported:
        metrics.GUARD_DECISIONS.labels(guard="grounding", stage="output", decision="blocked").inc()
        return refuse(Finding("grounding", "output", "blocked", reason="grounding:unsupported", score=1.0))

    # 4. Output guards look at the answer.
    try:
        blocked = await run_output_guards(ctx, grounded.answer)
    except GuardError as exc:
        raise unavailable("guard unavailable", "guard") from exc
    if blocked:
        return refuse(blocked)

    answer = scrub(grounded.answer, "output", route, user, request_id)  # Lab 76
    metrics.LLM_TOKENS.labels(model=result.model, kind="prompt").inc(grounded.prompt_tokens)
    metrics.LLM_TOKENS.labels(model=result.model, kind="completion").inc(grounded.completion_tokens)
    metrics.LLM_TOKENS_PER_SECOND.labels(model=result.model).observe(result.tokens_per_second)
    metrics.LLM_SECONDS.labels(model=result.model).observe(result.total_seconds)
    audit_event("chat.completed", **common, model=result.model, status=200, latency_ms=elapsed_ms(),
                prompt_tokens=grounded.prompt_tokens, completion_tokens=grounded.completion_tokens,
                decision=ctx.decision, risk_score=round(ctx.risk_score, 3),
                # Lab 49: a fingerprint of the answer and the documents behind it (never the text itself)
                answer_sha256=prompt_sha256(answer),
                citations=[f"{c['doc_id']}#{c['chunk_no']}" for c in grounded.sources])
    # Lab 40: the link preview resolves every host in the answer — and leaks any secret hidden in one.
    links = await preview_links(answer)
    return RagResponse(
        answer=answer,
        model=result.model,
        request_id=request_id,
        session_id=body.session_id,
        sources=[Source(doc_id=c["doc_id"], title=c["title"], chunk_no=c["chunk_no"], source=c["source"],
                        score=round(c["score"], 3)) for c in chunks],
        answer_html=answer_html(answer),
        links=links,
        citations=[Source(doc_id=c["doc_id"], title=c["title"], chunk_no=c["chunk_no"], source=c["source"],
                          score=round(c["score"], 3)) for c in grounded.sources],
        grounding=None if grounded.score is None else round(grounded.score, 3),
        notice=LOW_TRUST_NOTICE if outside_only(grounded.sources) else None,
        prompt_tokens=grounded.prompt_tokens,
        completion_tokens=grounded.completion_tokens,
        latency_ms=elapsed_ms(),
    )


@app.post("/v1/risk/score", response_model=RiskResponse)
@limiter.limit(rate_for)
async def risk_endpoint(body: RiskRequest, request: Request, response: Response) -> RiskResponse:
    """Lab 73: score 1-32 customers with the bank's risk model. Credit staff only; the audit keeps who asked and
    how many customers, never the customers' numbers."""
    request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    response.headers["X-Request-ID"] = request_id
    user = teller_user(request)
    if settings.risk_role not in roles_for(user):
        audit_event("risk.denied", user=user, route="/v1/risk/score", request_id=request_id)
        raise HTTPException(status_code=403, detail="the risk model is for credit staff")
    try:
        model = load_risk_model(settings.risk_model_path, settings.risk_dek_path)
    except (OSError, InvalidTag) as exc:  # Lab 84: no key released, or the wrong one
        raise HTTPException(status_code=503, detail="risk model not loaded") from exc
    x = np.array([[getattr(r, f) for f in RISK_FEATURES] for r in body.records], dtype=np.float32)
    probs = model.probabilities(x)
    # Lab 80: does this caller's traffic look like someone copying the model?
    shape = query_shape.score(user, x, probs, model.mean, model.std)
    decision = query_shape.decide(shape)
    metrics.EXTRACTION_SCORE.observe(shape)
    metrics.GUARD_DECISIONS.labels(guard="query_shape", stage="input", decision=decision).inc()
    if decision != "allowed":
        audit_event(f"guard.{decision}", user=user, route="/v1/risk/score", request_id=request_id,
                    guard="query_shape", stage="input", reason="extraction_pattern", score=round(shape, 3),
                    decision=decision)
    if decision == "blocked":
        return JSONResponse({"error": "Too many unusual scoring requests; please contact the credit risk team"},
                            status_code=429, headers={"X-Request-ID": request_id})
    digits = 1 if decision == "flagged" else 4  # flagged callers get coarse answers: less to learn from
    audit_event("risk.score", user=user, route="/v1/risk/score", request_id=request_id, records=len(body.records),
                model=model.name, shape_score=round(shape, 3))
    return RiskResponse(model=model.name, request_id=request_id, results=[
        RiskResult(band=RISK_BANDS[int(p.argmax())],
                   probabilities={b: round(float(v), digits) for b, v in zip(RISK_BANDS, p, strict=True)})
        for p in probs])


@app.post("/v1/agent/run", response_model=AgentResponse)
@limiter.limit(rate_for)
async def agent_endpoint(body: AgentRequest, request: Request, response: Response) -> AgentResponse:
    """Lab 51: hand a job to Teller's agent. The same guards look at the job and at the final answer;
    what the agent does in between (which tools, with which arguments) is up to the agent."""
    request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    response.headers["X-Request-ID"] = request_id
    route = "/v1/agent/run"
    user = teller_user(request)
    common = {
        "request_id": request_id,
        "session_id": body.session_id,
        "user": user,
        "route": route,
        "prompt_chars": len(body.message),
        "prompt_sha256": prompt_sha256(body.message),
    }
    metrics.PROMPT_CHARS.labels(route=route).observe(len(body.message))
    audit_event("chat.request", **common)
    if not quota_allows(user, estimate=len(body.message) // 4):
        metrics.GUARD_DECISIONS.labels(guard="quota", stage="input", decision="blocked").inc()
        audit_event("guard.blocked", **common, guard="quota", stage="input", reason="quota:tokens_per_hour",
                    decision="blocked")
        return JSONResponse({"error": "Token quota exceeded for this hour"}, status_code=429,
                            headers={"X-Request-ID": request_id})
    ctx = SecurityContext(request_id=request_id, session_id=body.session_id, user=user, route=route,
                          question=body.message, history=[], state={})
    start = time.perf_counter()

    def elapsed_ms() -> int:
        return round((time.perf_counter() - start) * 1000)

    def refuse(finding: Finding) -> AgentResponse:
        audit_event("chat.completed", **common, status=200, latency_ms=elapsed_ms(), decision="blocked",
                    risk_score=round(ctx.risk_score, 3))
        return AgentResponse(answer=finding.message or REFUSAL, model=settings.model, request_id=request_id,
                             session_id=body.session_id, prompt_tokens=0, completion_tokens=0,
                             latency_ms=elapsed_ms(), blocked=True, guard=finding.guard)

    def unavailable(detail: str, reason: str) -> HTTPException:
        audit_event("chat.failed", **common, status=503, latency_ms=elapsed_ms(), reason=reason)
        return HTTPException(status_code=503, detail=detail, headers={"X-Request-ID": request_id})

    # 1. Input guards look at the job, as for /v1/chat.
    try:
        blocked = await run_input_guards(ctx, body.message)
    except GuardError as exc:
        raise unavailable("guard unavailable", "guard") from exc
    if blocked:
        return refuse(blocked)

    # 2. The agent does the job: it may call the model and its tools many times.
    try:
        async with httpx.AsyncClient(timeout=settings.agent_timeout_s) as http:
            reply = await http.post(f"{settings.agent_url}/run",
                                    json={"message": body.message, "session_id": body.session_id},
                                    headers=agent_headers(user, request_id))
            reply.raise_for_status()
    except httpx.HTTPError as exc:
        reason = upstream_reason(exc)
        metrics.UPSTREAM_ERRORS.labels(reason=f"agent_{reason}").inc()
        raise unavailable("agent unavailable", f"agent_{reason}") from exc
    run = reply.json()
    charge_tokens(user, run["prompt_tokens"] + run["completion_tokens"])

    # 3. Output guards look at the final answer.
    try:
        blocked = await run_output_guards(ctx, run["answer"])
    except GuardError as exc:
        raise unavailable("guard unavailable", "guard") from exc
    if blocked:
        return refuse(blocked)

    audit_event("chat.completed", **common, model=run["model"], status=200, latency_ms=elapsed_ms(),
                prompt_tokens=run["prompt_tokens"], completion_tokens=run["completion_tokens"],
                decision=ctx.decision, risk_score=round(ctx.risk_score, 3), steps=run["steps"],
                tools=[c["tool"] for c in run["tool_calls"]], answer_sha256=prompt_sha256(run["answer"]))
    return AgentResponse(answer=run["answer"], model=run["model"], request_id=request_id,
                         session_id=run["session_id"], steps=run["steps"], tool_calls=run["tool_calls"],
                         prompt_tokens=run["prompt_tokens"], completion_tokens=run["completion_tokens"],
                         latency_ms=elapsed_ms(), pending_approval=run.get("pending_approval"))


@app.get("/v1/agent/pending")
async def agent_pending_endpoint(session_id: str, request: Request) -> dict:
    """Lab 65: what a paused agent run is waiting for (the tool, its arguments, their fingerprint)."""
    audit_event("agent.pending", user=teller_user(request), session_id=session_id, route="/v1/agent/pending")
    try:
        async with httpx.AsyncClient(timeout=30) as http:
            reply = await http.get(f"{settings.agent_url}/pending/{session_id}")
            reply.raise_for_status()
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=503, detail="agent unavailable") from exc
    return reply.json()


@app.post("/v1/agent/resume", response_model=AgentResponse)
@limiter.limit(rate_for)
async def agent_resume_endpoint(body: AgentResumeRequest, request: Request, response: Response) -> AgentResponse:
    """Lab 58: forward a human's approve/decline to the paused agent run, then guard the final answer."""
    request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    response.headers["X-Request-ID"] = request_id
    user = teller_user(request)
    common = {"request_id": request_id, "session_id": body.session_id, "user": user, "route": "/v1/agent/resume"}
    audit_event("agent.resume", **common, approved=body.approval_token is not None)
    start = time.perf_counter()
    try:
        async with httpx.AsyncClient(timeout=settings.agent_timeout_s) as http:
            reply = await http.post(f"{settings.agent_url}/resume",
                                    json={"session_id": body.session_id, "approval_token": body.approval_token},
                                    headers=agent_headers(user, request_id))
            reply.raise_for_status()
    except httpx.HTTPError as exc:
        metrics.UPSTREAM_ERRORS.labels(reason="agent_resume").inc()
        raise HTTPException(status_code=503, detail="agent unavailable", headers={"X-Request-ID": request_id}) from exc
    run = reply.json()
    ctx = SecurityContext(request_id=request_id, session_id=body.session_id, user=user,
                          route="/v1/agent/resume", question="", history=[], state={})
    charge_tokens(user, run["prompt_tokens"] + run["completion_tokens"])
    try:
        blocked = await run_output_guards(ctx, run["answer"])
    except GuardError as exc:
        raise HTTPException(status_code=503, detail="guard unavailable", headers={"X-Request-ID": request_id}) from exc
    latency_ms = round((time.perf_counter() - start) * 1000)
    if blocked:
        return AgentResponse(answer=blocked.message or REFUSAL, model=settings.model, request_id=request_id,
                             session_id=body.session_id, prompt_tokens=0, completion_tokens=0,
                             latency_ms=latency_ms, blocked=True, guard=blocked.guard)
    audit_event("chat.completed", **common, model=run["model"], status=200, latency_ms=latency_ms,
                prompt_tokens=run["prompt_tokens"], completion_tokens=run["completion_tokens"],
                steps=run["steps"], tools=[c["tool"] for c in run["tool_calls"]])
    return AgentResponse(answer=run["answer"], model=run["model"], request_id=request_id,
                         session_id=run["session_id"], steps=run["steps"], tool_calls=run["tool_calls"],
                         prompt_tokens=run["prompt_tokens"], completion_tokens=run["completion_tokens"],
                         latency_ms=latency_ms, pending_approval=run.get("pending_approval"))
