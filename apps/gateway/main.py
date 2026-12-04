"""Teller's gateway: the bank staff's front door to the model."""
import time
import uuid

import httpx
from fastapi import FastAPI, HTTPException, Request, Response
from ollama import ResponseError

from apps.gateway.client import chat, ollama_client
from apps.gateway.schemas import ChatRequest, ChatResponse
from apps.gateway.settings import settings

SYSTEM_PROMPT = (
    "You are Teller, the AI assistant of Halcyon Reserve Bank. "
    "Answer questions from bank staff clearly and briefly."
)

app = FastAPI(title="Teller gateway", version="1.0.0")
model_client = ollama_client(settings)


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "ok", "model": settings.model}


@app.post("/v1/chat", response_model=ChatResponse)
def chat_endpoint(body: ChatRequest, request: Request, response: Response) -> ChatResponse:
    request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    response.headers["X-Request-ID"] = request_id
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": body.message},
    ]
    start = time.perf_counter()
    try:
        result = chat(messages, settings, model_client)
    except (ConnectionError, httpx.HTTPError, ResponseError) as exc:
        raise HTTPException(
            status_code=503, detail="model unavailable", headers={"X-Request-ID": request_id}
        ) from exc
    return ChatResponse(
        answer=result.answer,
        model=result.model,
        request_id=request_id,
        session_id=body.session_id,
        prompt_tokens=result.prompt_tokens,
        completion_tokens=result.completion_tokens,
        latency_ms=round((time.perf_counter() - start) * 1000),
    )
