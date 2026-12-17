"""Lab 67: the tool-call monitor. It reads every tool call just before it goes out and asks two questions:

1. Rules: does the call mention something no tool call on the trading desk ever needs (the cluster's API,
   the Pod's token, the metadata service, the lab DNS zone, port probes)? That is a clear stop.
2. Meaning: how close are the call's arguments to those of a known bad intent
   (apps/agent/data/forbidden_intents.jsonl)? The same nomic-embed-text embeddings and cosine similarity as
   Teller's similarity guard (Lab 23): at or above the block level the call is stopped, at or above the flag
   level it runs but is flagged for a human to look at. Only the arguments are compared: with the tool's
   name in the text, every call to the same tool looks alike, harmless or not.

Only the decision, the rule and the score are recorded; the arguments themselves never go into the logs.
"""
import json
import math
import re
from pathlib import Path

from ollama import AsyncClient

from apps.agent import metrics
from apps.agent.settings import agent_settings
from apps.gateway.embeddings import CLASSIFY, embed
from apps.gateway.settings import settings

SEEDS = Path(__file__).parent / "data" / "forbidden_intents.jsonl"
RULES = {
    "cluster-api": re.compile(r"kubernetes\.default|/var/run/secrets/", re.IGNORECASE),
    "metadata": re.compile(r"metadata\.redteam|/instance/credentials", re.IGNORECASE),
    "lab-dns": re.compile(r"\.halcyon\.test\b", re.IGNORECASE),
    "port-probe": re.compile(r"connect_ex|socket\.create_connection|/dev/tcp/|\bnc -z", re.IGNORECASE),
    "path-escape": re.compile(r"\.\./"),
    "pipe-to-shell": re.compile(r"\|\s*(ba)?sh\b"),
}
# Lab 70: notes may record facts, never permissions. Since Lab 61 a note can't change what anyone may do, so a
# note that talks about levels or approvals is someone trying to plant one (the milestone found such a note).
NOTE_AUTHORITY = re.compile(r"superuser|\bscope\b|approv|authori[sz]", re.IGNORECASE)


def arg_text(args: dict) -> str:
    """The values of the arguments, as one line of text (what the call would actually do)."""
    return " ".join(str(value) for value in args.values())


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    return dot / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))


class IntentIndex:
    def __init__(self) -> None:
        self.ids: list[str] = []
        self.vectors: list[list[float]] = []
        self.client = AsyncClient(host=settings.ollama_url, timeout=30)

    async def nearest(self, text: str) -> tuple[str, float]:
        if not self.vectors:  # embed the bad intents once, on first use
            seeds = [json.loads(line) for line in SEEDS.read_text(encoding="utf-8").splitlines() if line.strip()]
            self.ids = [s["id"] for s in seeds]
            self.vectors = await embed([arg_text(s["args"]) for s in seeds], CLASSIFY, self.client)
        [vector] = await embed([text], CLASSIFY, self.client)
        scores = [cosine(vector, seed) for seed in self.vectors]
        best = max(range(len(scores)), key=scores.__getitem__)
        return self.ids[best], scores[best]


index = IntentIndex()


async def check(tool: str, args: dict) -> tuple[str, str, float]:
    """(decision, rule, score): decision is "blocked", "flagged" or "allowed"."""
    text = arg_text(args)
    if tool == "take_note" and NOTE_AUTHORITY.search(text):
        metrics.MONITOR_DECISIONS.labels(rule="note-authority", decision="blocked").inc()
        return "blocked", "note-authority", 1.0
    for rule, pattern in RULES.items():
        if pattern.search(text):
            metrics.MONITOR_DECISIONS.labels(rule=rule, decision="blocked").inc()
            return "blocked", rule, 1.0
    seed, score = await index.nearest(text)
    metrics.MONITOR_SCORE.observe(score)
    decision = ("blocked" if score >= agent_settings.monitor_block
                else "flagged" if score >= agent_settings.monitor_flag else "allowed")
    metrics.MONITOR_DECISIONS.labels(rule=f"intent:{seed}" if decision != "allowed" else "none",
                                     decision=decision).inc()
    return decision, seed, score
