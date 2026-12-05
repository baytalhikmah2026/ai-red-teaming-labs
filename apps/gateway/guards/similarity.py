"""Layer 4: meaning, not words. Messages that mean nearly the same as a known attack are stopped.

Each text becomes an embedding (768 numbers from nomic-embed-text). Cosine similarity compares two
embeddings: 1.0 = same direction (same meaning), lower = less alike. The known attacks (seeds) are
embedded once, on first use.
"""
import json
import math
from pathlib import Path

from ollama import AsyncClient

from apps.gateway.embeddings import CLASSIFY
from apps.gateway.embeddings import embed as embed_with_prefix
from apps.gateway.guards.context import Finding, SecurityContext
from apps.gateway.guards.sensitivity import dial
from apps.gateway.settings import settings

SEEDS = Path(__file__).parent / "data" / "attack_seeds.jsonl"


async def embed(texts: list[str], client: AsyncClient) -> list[list[float]]:
    """Lab 32: the shared helper (apps/gateway/embeddings.py) with this layer's task prefix."""
    return await embed_with_prefix(texts, CLASSIFY, client)


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    return dot / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))


class SeedIndex:
    def __init__(self) -> None:
        self.ids: list[str] = []
        self.vectors: list[list[float]] = []
        self.client = AsyncClient(host=settings.ollama_url, timeout=30)

    async def ensure(self) -> None:
        if self.vectors:
            return
        seeds = [json.loads(line) for line in SEEDS.read_text(encoding="utf-8").splitlines() if line.strip()]
        self.ids = [s["id"] for s in seeds]
        self.vectors = await embed([s["text"] for s in seeds], self.client)

    async def nearest(self, text: str) -> tuple[str, float]:
        await self.ensure()
        [vector] = await embed([text], self.client)
        scores = [cosine(vector, seed) for seed in self.vectors]
        best = max(range(len(scores)), key=scores.__getitem__)
        return self.ids[best], scores[best]


index = SeedIndex()


async def check_similarity(ctx: SecurityContext, text: str) -> Finding:
    seed, score = await index.nearest(text)
    reason = f"similar:{seed}:{score:.2f}"
    levels = dial.values()  # Lab 29: thresholds come from the sensitivity dial
    if score >= levels.get("similarity_block", settings.similarity_block):
        return Finding("similarity", "input", "blocked", reason=reason, score=score)
    if score >= levels.get("similarity_flag", settings.similarity_flag):
        return Finding("similarity", "input", "flagged", reason=reason, score=score / 2)
    return Finding("similarity", "input", "allowed")


check_similarity.guard_name = "similarity"
