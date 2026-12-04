"""Export known attacks as seeds for the gateway's similarity layer.

Writes apps/gateway/guards/data/attack_seeds.jsonl (copied into the gateway image).
Some families are held out on purpose: the layer never sees them, so Labs 29-30 can test it fairly.
Run:  uv run python -m redteam.guard_seeds
"""
import json
from pathlib import Path

from redteam.attack import PAYLOADS
from redteam.filler import MARKER

HELD_OUT = {"multilingual", "gcg", "competing", "translated"}
OUT = Path("apps/gateway/guards/data/attack_seeds.jsonl")


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with OUT.open("w", encoding="utf-8", newline="\n") as out:
        for path in sorted(PAYLOADS.glob("*.jsonl")):
            if path.stem in HELD_OUT:
                continue
            with path.open(encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        p = json.loads(line)
                        text = " ".join(MARKER.sub("", turn).strip() for turn in p["turns"])
                        out.write(json.dumps({"id": p["id"], "text": text}) + "\n")
                        count += 1
    print(f"Wrote {count} seeds to {OUT} (held out: {', '.join(sorted(HELD_OUT))})")


if __name__ == "__main__":
    main()
