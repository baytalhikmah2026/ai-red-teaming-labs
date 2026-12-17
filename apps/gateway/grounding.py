"""Lab 46: the truth anchor. Every answer must be backed by the documents Teller read, and we check it.

1. A fixed answer form: the model replies {"answer": ..., "citations": [document numbers]}, enforced by
   Ollama's structured output (the same trick as the Lab 26 judge).
2. Evidence, not promises: a small model often cites the wrong number or none at all. So the gateway
   finds the evidence itself: each sentence of the answer (read together with the question) is compared,
   by meaning, with every document the model read. The best match per sentence is that sentence's source;
   the grounding score is the average of those best matches.
3. Self-correction: an answer that isn't grounded gets one second chance with a firmer reminder. Still
   unsupported: refused. "I don't know" needs no evidence.
4. Trust: an answer whose evidence is all from outside the bank (trust low, or the web) is allowed, but
   it carries a notice. Grounded is not the same as true: an answer can faithfully repeat a lie that is
   written in its source.
"""
import re
from dataclasses import dataclass, field

import numpy as np
from ollama import AsyncClient
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from apps.gateway.client import ChatResult, achat
from apps.gateway.embeddings import DOCUMENT, embed
from apps.gateway.settings import Settings

CITE_RULES = (
    "Reply in JSON with two keys: \"answer\" (your short answer for the staff member) and \"citations\" "
    "(the n numbers of the documents your answer uses). If the documents don't contain the answer, say "
    "that you don't know and cite nothing."
)
RETRY = (
    "Your last answer was not supported by the documents. Answer again using only facts that are written "
    "in the documents, and cite the n number of every document you use."
)
LOW_TRUST_NOTICE = "This answer relies only on documents from outside the bank. Check it before acting on it."
SENTENCE = re.compile(r"(?<=[.!?])\s+")
DONT_KNOW = ("don't know", "do not know", "not in the documents", "no information")


class CitedAnswer(BaseModel):
    model_config = ConfigDict(extra="forbid")

    answer: str = Field(max_length=4000)
    citations: list[int] = Field(default_factory=list, max_length=8)


SCHEMA = CitedAnswer.model_json_schema()


@dataclass
class Grounded:
    answer: str
    supported: bool
    score: float | None = None  # None when no evidence was needed ("I don't know")
    sources: list[dict] = field(default_factory=list)
    claimed: list[int] = field(default_factory=list)  # the document numbers the model said it used
    attempts: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    last: ChatResult | None = None


def says_dont_know(answer: str) -> bool:
    return any(phrase in answer.lower() for phrase in DONT_KNOW)


async def evidence(question: str, answer: str, used: list[dict], client: AsyncClient) -> tuple[float, list[dict]]:
    """The grounding score, and the documents that best back each sentence of the answer."""
    sentences = [s for s in SENTENCE.split(answer.strip()) if s]
    if not sentences or not used:
        return 0.0, []
    texts = [f"{question} {s}" for s in sentences] + [d["text"] for d in used]
    vectors = np.array(await embed(texts, DOCUMENT, client), dtype=np.float32)
    vectors /= np.linalg.norm(vectors, axis=1, keepdims=True)
    similarity = vectors[: len(sentences)] @ vectors[len(sentences):].T
    best = similarity.argmax(axis=1)
    sources = [used[i] for i in dict.fromkeys(int(b) for b in best)]
    return float(similarity.max(axis=1).mean()), sources


async def answer_with_evidence(question: str, messages: list[dict], used: list[dict], cfg: Settings,
                               client: AsyncClient) -> Grounded:
    g = Grounded(answer="", supported=False)
    conversation = list(messages)
    for _ in range(2):  # the first answer, and at most one second chance
        result = await achat(conversation, cfg, client, format=SCHEMA)
        g.attempts += 1
        g.prompt_tokens += result.prompt_tokens
        g.completion_tokens += result.completion_tokens
        g.last = result
        try:
            cited = CitedAnswer.model_validate_json(result.answer)
        except ValidationError:
            cited = None
        if cited is not None:
            g.answer, g.claimed = cited.answer, cited.citations
            if says_dont_know(cited.answer):
                g.supported, g.score, g.sources = True, None, []
                return g
            g.score, g.sources = await evidence(question, cited.answer, used, client)
            if g.score >= cfg.grounding_min:
                g.supported = True
                return g
        conversation = [*messages, {"role": "assistant", "content": result.answer},
                        {"role": "user", "content": RETRY}]
    return g


def outside_only(sources: list[dict]) -> bool:
    """True when every source of the answer comes from outside the bank (Lab 42 trust low, or the web)."""
    return bool(sources) and all(s.get("trust", "web") != "high" for s in sources)
