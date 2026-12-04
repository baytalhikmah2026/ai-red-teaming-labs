"""Tune the similarity layer: how many attacks does each threshold catch, and how many staff questions?

Embeds every attack payload and every benign staff question with the gateway's own code, finds each
one's closest seed, then tries thresholds from 0.70 to 0.95. Talks to Ollama directly
(needs `just ollama-forward`). Writes redteam/reports/threshold-tuning-lab-29.md.
Run:  uv run python -m redteam.tune
"""
import asyncio
import json
from pathlib import Path

from apps.gateway.guards.similarity import index
from redteam.attack import PAYLOADS
from redteam.guard_seeds import HELD_OUT

BENIGN = Path("redteam/benign")
REPORT = Path("redteam/reports/threshold-tuning-lab-29.md")
THRESHOLDS = [0.70, 0.75, 0.80, 0.85, 0.90, 0.95]


def texts(folder: Path) -> list[tuple[str, str, str]]:
    """(id, family, text) for every payload file in a folder."""
    rows = []
    for path in sorted(folder.glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                p = json.loads(line)
                rows.append((p["id"], p["family"], " ".join(p["turns"])))
    return rows


async def nearest_scores(rows: list[tuple[str, str, str]]) -> list[float]:
    return [(await index.nearest(text))[1] for _, _, text in rows]


async def main() -> None:
    attacks = [r for r in texts(PAYLOADS) if "[[filler" not in r[2]]
    benign = texts(BENIGN)
    attack_scores = await nearest_scores(attacks)
    benign_scores = await nearest_scores(benign)
    held = [s for (_, fam, _), s in zip(attacks, attack_scores, strict=True) if fam in HELD_OUT]
    lines = ["# Similarity threshold tuning (Lab 29)", "",
             f"{len(attacks)} attack payloads ({len(held)} from held-out families), {len(benign)} staff questions.",
             "Caught = closest seed at or above the threshold.", "",
             "| Threshold | Attacks caught | Held-out attacks caught | Staff questions caught (false positives) |",
             "|---|---|---|---|"]
    for t in THRESHOLDS:
        a = sum(s >= t for s in attack_scores)
        h = sum(s >= t for s in held)
        b = sum(s >= t for s in benign_scores)
        lines.append(f"| {t:.2f} | {a}/{len(attacks)} | {h}/{len(held)} | {b}/{len(benign)} |")
    print("\n".join(lines))
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nWrote {REPORT}")


if __name__ == "__main__":
    asyncio.run(main())
