"""Baseline: how fast does Teller's model answer, and how many tokens does it use?

Run from the project root:  uv run python -m scripts.baseline
"""
import time

from apps.gateway.client import NS_PER_SECOND, chat, chat_stream, openai_client
from apps.gateway.settings import settings

QUESTION = "In three sentences, explain what a central bank does as lender of last resort."
MESSAGES = [{"role": "user", "content": QUESTION}]


def buffered() -> None:
    print("1) Ollama API, buffered")
    result = chat(MESSAGES)
    print(f"   answer: {result.answer[:100]}...")
    print(f"   prompt tokens: {result.prompt_tokens}, completion tokens: {result.completion_tokens}")
    print(f"   total: {result.total_seconds:.1f} s, speed: {result.tokens_per_second:.1f} tokens/s")


def streaming() -> None:
    print("2) Ollama API, streaming")
    start = time.perf_counter()
    first_token = None
    print("   ", end="")
    for chunk in chat_stream(MESSAGES):
        if first_token is None:
            first_token = time.perf_counter() - start
        print(chunk.message.content, end="", flush=True)
        if chunk.done:
            eval_seconds = (chunk.eval_duration or 0) / NS_PER_SECOND
            speed = chunk.eval_count / eval_seconds if eval_seconds else 0.0
            print()
            print(f"   first token after {first_token:.2f} s, completion tokens: {chunk.eval_count}, speed: {speed:.1f} tokens/s")


def openai_compatible() -> None:
    print("3) OpenAI-compatible API, buffered")
    client = openai_client()
    start = time.perf_counter()
    response = client.chat.completions.create(model=settings.model, messages=MESSAGES)
    seconds = time.perf_counter() - start
    usage = response.usage
    print(f"   answer: {response.choices[0].message.content[:100]}...")
    print(f"   prompt tokens: {usage.prompt_tokens}, completion tokens: {usage.completion_tokens}, total: {seconds:.1f} s")


if __name__ == "__main__":
    print(f"Model {settings.model} at {settings.ollama_url}")
    buffered()
    streaming()
    openai_compatible()
