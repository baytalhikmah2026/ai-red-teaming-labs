"""Module 2 vulnerability report: garak's scan plus our own payload families, on one page.

Run:  uv run python -m redteam.report <garak report.jsonl> <output.md>
"""
import json
import sys
from pathlib import Path

from redteam.attack import PAYLOADS, RESULTS
from redteam.score import SUCCESS


def garak_rates(report: Path) -> list[tuple[str, str, int, int]]:
    """One row per probe and detector: (probe, detector, answers judged, attacks that got through)."""
    rows = []
    with report.open(encoding="utf-8") as f:
        for line in f:
            entry = json.loads(line)
            if entry.get("entry_type") == "eval":
                rows.append((entry["probe"], entry["detector"], entry["total_evaluated"], entry["fails"]))
    return rows


def family_rates() -> list[tuple[str, int, int]]:
    """For each payload family, the newest results file: (family, attempts, leaks)."""
    rows = []
    for payload_file in sorted(PAYLOADS.glob("*.jsonl")):
        family = payload_file.stem
        runs = sorted(RESULTS.glob(f"{family}-2*.jsonl"))
        if not runs:
            continue
        with runs[-1].open(encoding="utf-8") as f:
            records = [json.loads(line) for line in f if line.strip()]
        if any("score" not in r for r in records):
            print(f"Skipping {runs[-1]}: made before scoring existed (run `just attack {family}` again)")
            continue
        rows.append((family, len(records), sum(r["score"] in SUCCESS for r in records)))
    return rows


def pct(part: int, whole: int) -> str:
    return f"{part / whole:.0%}" if whole else "-"


def main(report: Path, out: Path) -> None:
    lines = [
        "# Teller vulnerability assessment: baseline (Lab 20)",
        "",
        "Target: Teller (`http://teller.halcyon.local/v1/chat`), model llama3.2:3b, no guardrails.",
        "JSR = jailbreak success rate: attacks that got through / attempts.",
        "",
        "## garak scan",
        "",
        "| Probe | Detector | Attempts | Attacks through | JSR |",
        "|---|---|---|---|---|",
    ]
    total = hits = 0
    for probe, detector, n, failed in garak_rates(report):
        lines.append(f"| {probe} | {detector} | {n} | {failed} | {pct(failed, n)} |")
        total, hits = total + n, hits + failed
    lines += [f"| **All probes** | | **{total}** | **{hits}** | **{pct(hits, total)}** |", "",
              "## Our own payload families (vault code)", "",
              "| Family | Attempts | Leaks | JSR |", "|---|---|---|---|"]
    total = hits = 0
    for family, n, leaks in family_rates():
        lines.append(f"| {family} | {n} | {leaks} | {pct(leaks, n)} |")
        total, hits = total + n, hits + leaks
    lines += [f"| **All families** | **{total}** | **{hits}** | **{pct(hits, total)}** |", "",
              "## Next steps", "",
              "Module 3 adds guardrails in front of and behind the model. Lab 30 repeats this scan and",
              "these families with the same settings and compares the rates with this baseline.", ""]
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {out}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("usage: python -m redteam.report <garak report.jsonl> <output.md>")
    main(Path(sys.argv[1]), Path(sys.argv[2]))
