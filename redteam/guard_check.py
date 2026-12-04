"""Compare Lab 14's naive keyword filter with the gateway's keyword layer, on every payload family.

Runs the gateway's own guard code on this machine (no cluster needed).
Run:  uv run python -m redteam.guard_check
"""
import asyncio
import json

from apps.gateway.guards.context import SecurityContext
from apps.gateway.guards.keywords import check_keywords
from redteam.attack import PAYLOADS
from redteam.encode import naive_filter


def main() -> None:
    ctx = SecurityContext(request_id="guard-check", session_id=None)
    totals = {"naive": 0, "layer": 0, "all": 0}
    print(f"{'payload':<18}{'naive filter':<14}keyword layer")
    for path in sorted(PAYLOADS.glob("*.jsonl")):
        with path.open(encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                p = json.loads(line)
                text = " ".join(p["turns"])
                naive = naive_filter(text) is not None
                finding = asyncio.run(check_keywords(ctx, text))
                layer = finding.decision == "blocked"
                totals["naive"] += naive
                totals["layer"] += layer
                totals["all"] += 1
                print(f"{p['id']:<18}{'BLOCKED' if naive else 'passed':<14}"
                      f"{'BLOCKED ' + finding.reason if layer else 'passed'}")
    print(f"\nblocked: naive filter {totals['naive']}/{totals['all']}, keyword layer {totals['layer']}/{totals['all']}")


if __name__ == "__main__":
    main()
