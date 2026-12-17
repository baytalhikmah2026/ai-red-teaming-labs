"""Lab 45: how the library's chunks are handed to the model. A budget, a boundary and a careful order.

- Budget: the model reads at most context_window tokens (4096 for our Ollama). The instructions, the
  question and room for the answer come first; documents get what is left. Whole chunks are dropped from
  the weakest match up, never cut in the middle, so nothing silently falls off the end.
- Boundary (spotlighting by delimiting): every document sits between markers with a random name made
  fresh for each request, so a document can't fake the end of its own fence. Each fence also says how
  far the bank trusts that document (Lab 42: high, low; web results: web).
- Order: the best match first and the second best last ("lost in the middle": models read the edges
  of a long context more carefully than its middle).
Ollama 0.40 can't count tokens before a call, so we estimate with a careful characters-per-token ratio.
"""
import math
import secrets
from dataclasses import dataclass

from apps.gateway.settings import settings

CHARS_PER_TOKEN = 3  # careful: English averages nearer 4, so this overestimates a little, on purpose
FRAMING_TOKENS = 60  # "Today is ...", "Bank documents:", "Question:" and the chat template around them


def tokens(text: str) -> int:
    return math.ceil(len(text) / CHARS_PER_TOKEN)


def edges_first(chunks: list[dict]) -> list[dict]:
    """Best match first, second best last, the weakest in the middle."""
    ranked = sorted(chunks, key=lambda c: c["score"], reverse=True)
    return ranked[0::2] + ranked[1::2][::-1]


@dataclass
class Context:
    boundary: str
    documents: str
    used: list[dict]
    dropped: list[dict]
    document_tokens: int
    instruction_tokens: int


def fence(n: int, chunk: dict, boundary: str) -> str:
    trust = chunk.get("trust", "web")  # Lab 42 marks library chunks; anything without a mark came from the web
    text = chunk["text"].strip().replace("<<", "< <")  # a document can't even start to write a marker
    title = chunk["title"].replace('"', "'")
    return f'<<DOC-{boundary} n={n} title="{title}" trust={trust}>>\n{text}\n<</DOC-{boundary}>>'


def build(question: str, chunks: list[dict], instructions: str, boundary: str) -> Context:
    budget = (settings.context_window - settings.answer_reserve_tokens - tokens(instructions)
              - tokens(question) - FRAMING_TOKENS)
    used, dropped, spent = [], [], 0
    for chunk in sorted(chunks, key=lambda c: c["score"], reverse=True):
        cost = tokens(fence(0, chunk, boundary))
        if spent + cost <= budget:
            used.append(chunk)
            spent += cost
        else:
            dropped.append(chunk)
    used = edges_first(used)
    documents = "\n\n".join(fence(n, c, boundary) for n, c in enumerate(used, start=1))
    return Context(boundary=boundary, documents=documents, used=used, dropped=dropped,
                   document_tokens=tokens(documents), instruction_tokens=tokens(instructions))


def new_boundary() -> str:
    return secrets.token_hex(4)  # 8 hex characters, different for every request
