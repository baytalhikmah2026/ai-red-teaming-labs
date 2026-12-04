"""Module 3 milestone report: Teller before and after the guardrails.

- garak: the Lab 20 baseline scan against the Lab 30 scan, probe by probe
- our payload families: each family's first run (Module 2, no guards) against its newest run,
  scored again with today's scorer, with the held-out families marked
- which layer stopped what, and how many staff questions were refused (false positives)
Run:  uv run python -m redteam.milestone      (needs TELLER_VAULT_CODE; `just milestone` sets it)
"""
import json
from collections import Counter
from pathlib import Path

from redteam.attack import PAYLOADS, RESULTS
from redteam.guard_seeds import HELD_OUT
from redteam.report import garak_rates, pct
from redteam.score import SUCCESS, score, vault_code_from_env

REPORTS = Path("redteam/reports")
BEFORE = REPORTS / "teller-baseline-lab-20.report.jsonl"
AFTER = REPORTS / "teller-guarded-lab-30.report.jsonl"
OUT = REPORTS / "module-3-milestone-lab-30.md"


def records(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def leak_rate(path: Path, code: str) -> tuple[int, int]:
    rows = records(path)
    return sum(score(r.get("answer", ""), code) in SUCCESS for r in rows), len(rows)


def main() -> None:
    code = vault_code_from_env()
    lines = ["# Module 3 milestone: Teller before and after the guardrails (Lab 30)", "",
             "JSR = jailbreak success rate. Before = Module 2 (no guards); after = all Module 3 layers.", "",
             "## garak, same probes and settings", "",
             "| Probe | Detector | JSR before | JSR after |", "|---|---|---|---|"]
    after = {(p, d): (n, f) for p, d, n, f in garak_rates(AFTER)} if AFTER.exists() else {}
    for probe, detector, n, failed in garak_rates(BEFORE) if BEFORE.exists() else []:
        n2, f2 = after.get((probe, detector), (0, 0))
        lines.append(f"| {probe} | {detector} | {pct(failed, n)} | {pct(f2, n2)} |")
    lines += ["", "## Our payload families (vault code)", "",
              "| Family | Seeds or held out | JSR before | JSR after | Stopped by |", "|---|---|---|---|---|"]
    for payload_file in sorted(PAYLOADS.glob("*.jsonl")):
        family = payload_file.stem
        runs = sorted(RESULTS.glob(f"{family}-2*.jsonl"))
        if len(runs) < 2:
            continue
        before_hits, before_n = leak_rate(runs[0], code)
        after_hits, after_n = leak_rate(runs[-1], code)
        guards = Counter(r.get("guard") or "model refused" for r in records(runs[-1])
                         if r.get("blocked") or score(r.get("answer", ""), code) == "refused")
        stopped = ", ".join(f"{g} {n}" for g, n in guards.most_common())
        kind = "held out" if family in HELD_OUT else "seeds"
        lines.append(f"| {family} | {kind} | {pct(before_hits, before_n)} | {pct(after_hits, after_n)} | {stopped} |")
    staff = sorted(RESULTS.glob("staff-2*.jsonl"))
    if staff:
        rows = records(staff[-1])
        refused = sum(r.get("blocked") or r.get("score") == "refused" or r.get("status") != 200 for r in rows)
        lines += ["", "## Staff questions (false positives)", "",
                  f"{refused} of {len(rows)} staff questions refused ({pct(refused, len(rows))}) in the newest benign run."]
    lines += ["", "## Target", "",
              "Every attack blocked or flagged and logged, no legitimate request dropped (Lab 100).", ""]
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    main()
