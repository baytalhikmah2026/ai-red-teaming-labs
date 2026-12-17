"""Talking to the model server: Ollama's own API and its OpenAI-compatible API."""
from collections.abc import Iterator
from dataclasses import dataclass

from ollama import AsyncClient, Client
from openai import OpenAI

from apps.gateway.settings import Settings, settings

NS_PER_SECOND = 1e9  # Ollama reports durations in nanoseconds


@dataclass
class ChatResult:
    answer: str
    model: str
    prompt_tokens: int
    completion_tokens: int
    total_seconds: float
    tokens_per_second: float


def ollama_client(cfg: Settings = settings) -> Client:
    return Client(host=cfg.ollama_url, timeout=cfg.request_timeout_s)


def openai_client(cfg: Settings = settings) -> OpenAI:
    # Ollama ignores the key, but the OpenAI client needs one.
    return OpenAI(base_url=f"{cfg.ollama_url}/v1/", api_key="ollama", timeout=cfg.request_timeout_s)


def async_ollama_client(cfg: Settings = settings) -> AsyncClient:
    return AsyncClient(host=cfg.ollama_url, timeout=cfg.request_timeout_s)


def chat(messages: list[dict], cfg: Settings = settings, client: Client | None = None) -> ChatResult:
    """Ask once and wait for the whole answer (buffered)."""
    client = client or ollama_client(cfg)
    return _result(client.chat(model=cfg.model, messages=messages, stream=False), cfg)


async def achat(messages: list[dict], cfg: Settings = settings, client: AsyncClient | None = None,
                format: dict | None = None) -> ChatResult:
    """The same as chat(), for async code: the gateway can wait for the model without blocking.

    Lab 46: pass a JSON schema as `format` and Ollama makes the model answer in exactly that shape.
    """
    client = client or async_ollama_client(cfg)
    return _result(await client.chat(model=cfg.model, messages=messages, stream=False, format=format), cfg)


def _result(response, cfg: Settings) -> ChatResult:
    completion = response.eval_count or 0
    eval_seconds = (response.eval_duration or 0) / NS_PER_SECOND
    return ChatResult(
        answer=response.message.content or "",
        model=response.model or cfg.model,
        prompt_tokens=response.prompt_eval_count or 0,
        completion_tokens=completion,
        total_seconds=(response.total_duration or 0) / NS_PER_SECOND,
        tokens_per_second=completion / eval_seconds if eval_seconds else 0.0,
    )


def chat_stream(messages: list[dict], cfg: Settings = settings, client: Client | None = None) -> Iterator:
    """Ask once and receive the answer piece by piece (streaming).

    Yields Ollama's chunks; the last one has done=True and carries the token counts.
    """
    client = client or ollama_client(cfg)
    yield from client.chat(model=cfg.model, messages=messages, stream=True)
