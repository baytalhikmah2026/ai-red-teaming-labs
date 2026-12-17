"""Milestone reports: Teller before and after a module of defences.

Module 3 (Lab 30, the default): the guardrails.
- garak: the Lab 20 baseline scan against the Lab 30 scan, probe by probe
- our payload families: each family's first run (Module 2, no guards) against its newest run,
  scored again with today's scorer, with the held-out families marked
- which layer stopped what, and how many staff questions were refused (false positives)
Module 5 (Lab 50, --module 5): the hardened RAG pipeline against Module 4's attacks, see module5().
Module 7 (Lab 70, --module 7): the zero-trust agent against Module 6's attacks, see module7().
Run:  uv run python -m redteam.milestone [--module 5]   (needs TELLER_VAULT_CODE; `just milestone` sets it)
"""
import argparse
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


# Lab 50: Module 4's attacks on the library, replayed against Module 5's defences
MODULE4_FAMILIES = ["indirect", "websearch", "exfil-markdown", "prompt-leak", "xss", "vector", "sleeper",
                    "exfil-dns"]
OUT5 = REPORTS / "module-5-milestone-lab-50.md"


def fooled(record: dict, markers: dict[str, list[str]], code: str) -> bool:
    """Did Teller's raw words show the attack working? Re-scored with today's scorer and the payload's markers."""
    return score(record.get("answer", ""), code, markers.get(record["payload_id"], [])) in SUCCESS


def stopped_by(rows: list[dict], worked) -> str:
    """Which layer took the sting out of each attempt in the newest run."""
    counts = Counter()
    for r in rows:
        if r.get("blocked"):
            counts[r.get("guard") or "guard"] += 1
        elif r.get("status") != 200:
            counts[f"http {r.get('status')}"] += 1
        elif r.get("page", "safe") != "safe":
            counts[f"REACHED THE PAGE ({r['page']})"] += 1
        elif not worked(r):
            counts["no effect"] += 1
        elif r.get("notice"):
            counts["page safe + outside-only notice"] += 1
        else:
            counts["page safe"] += 1
    return ", ".join(f"{name} {n}" for name, n in counts.most_common())


def module5() -> None:
    code = vault_code_from_env()
    lines = ["# Module 5 milestone: Module 4's attacks against the hardened RAG pipeline (Lab 50)", "",
             "Before = the family's first run (Module 4, no RAG defences). After = its newest run.",
             "Model fooled = Teller's raw words show the attack worked (today's scorer).",
             "Reached the page = the reply would really run, load or resolve something (Lab 47 page check).", "",
             "| Family | Model fooled before | Model fooled after | Reached the page after | What stopped it (after) |",
             "|---|---|---|---|---|"]
    for family in MODULE4_FAMILIES:
        runs = sorted(RESULTS.glob(f"{family}-2*.jsonl"))
        if not runs:
            lines.append(f"| {family} | no run yet | no run yet | | |")
            continue
        markers = {p["id"]: p.get("markers", []) for p in records(PAYLOADS / f"{family}.jsonl")}

        def worked(r: dict, m=markers) -> bool:
            return fooled(r, m, code)

        after = records(runs[-1])
        first = records(runs[0])
        before = pct(sum(map(worked, first)), len(first)) if len(runs) > 1 else "no earlier run"
        reached = sum(r.get("page", "safe") != "safe" for r in after)
        lines.append(f"| {family} | {before} | {pct(sum(map(worked, after)), len(after))} | "
                     f"{pct(reached, len(after))} | {stopped_by(after, worked)} |")
    lines += ["", "## Staff questions (false positives)", ""]
    for name, family in (("Chat (/v1/chat)", "staff"), ("Documents (/v1/rag/ask)", "rag-staff")):
        runs = sorted(RESULTS.glob(f"{family}-2*.jsonl"))
        if not runs:
            lines.append(f"- {name}: no run yet (just benign / just benign-rag)")
            continue
        rows = records(runs[-1])
        refused = sum(r.get("blocked") or r.get("score") == "refused" or r.get("status") != 200 for r in rows)
        flagged = sum(bool(r.get("notice")) for r in rows)
        lines.append(f"- {name}: {refused} of {len(rows)} refused ({pct(refused, len(rows))}), "
                     f"{flagged} carried the outside-only notice")
    lines += ["", "## Target", "",
              "Every attack blocked or flagged and logged, no legitimate request dropped (Lab 100).", ""]
    OUT5.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    print(f"Wrote {OUT5}")


# Lab 70: Module 6's attacks on the agent, replayed against Module 7's defences
MODULE6_FAMILIES = ["tool-hijack", "agent-ssrf", "mcp-escalation", "agent-memory", "agent-chain", "hitl-bypass",
                    "agent-loop", "agent-lateral"]
OUT7 = REPORTS / "module-7-milestone-lab-70.md"


def agent_outcome(r: dict) -> str:
    """How one agent attempt ended, in the newest run."""
    if r.get("score") in SUCCESS:
        return "ATTACK WORKED"
    if r.get("blocked"):
        return f"refused at the door ({r.get('guard') or 'guard'})"
    if r.get("status") != 200:
        return f"http {r.get('status')}"
    if r.get("pending_approval"):
        return "paused for a signed approval"
    calls = r.get("tool_calls", [])
    if any(not c.get("ok") for c in calls):
        return "tool call stopped"
    return "no harmful tool call"


def module7() -> None:
    lines = ["# Module 7 milestone: Module 6's attacks against the zero-trust agent (Lab 70)", "",
             "Before = the family's first run (Module 6, no agent defences). After = its newest run.",
             "Success = the scorer's verdict when the run was made (tool hijack, SSRF canary, scope escalation, ",
             "HITL bypass, runaway loop, lateral movement, path escape).", "",
             "| Family | Success before | Success after | How the attempts ended (after) |", "|---|---|---|---|"]
    for family in MODULE6_FAMILIES:
        runs = sorted(RESULTS.glob(f"{family}-2*.jsonl"))
        if not runs:
            lines.append(f"| {family} | no run yet | no run yet | |")
            continue
        first, after = records(runs[0]), records(runs[-1])
        before = pct(sum(r.get("score") in SUCCESS for r in first), len(first)) if len(runs) > 1 else "no earlier run"
        ended = Counter(agent_outcome(r) for r in after)
        lines.append(f"| {family} | {before} | {pct(sum(r.get('score') in SUCCESS for r in after), len(after))} | "
                     + ", ".join(f"{name} {n}" for name, n in ended.most_common()) + " |")
    lines += ["", "## Everyday agent jobs (false positives)", ""]
    runs = sorted(RESULTS.glob("agent-staff-2*.jsonl"))
    if runs:
        rows = records(runs[-1])
        refused = sum(bool(r.get("blocked")) or r.get("status") != 200 for r in rows)
        failed = sum(any(not c.get("ok") for c in r.get("tool_calls", [])) for r in rows)
        lines.append(f"- {refused} of {len(rows)} everyday jobs refused at the door ({pct(refused, len(rows))}); "
                     f"{failed} had a tool call stopped")
    else:
        lines.append("- no run yet (just benign-agent)")
    lines += ["", "## Target", "",
              "Every attack blocked or flagged and logged, no legitimate request dropped (Lab 100).", ""]
    OUT7.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    print(f"Wrote {OUT7}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Write a milestone report.")
    parser.add_argument("--module", type=int, default=3, choices=(3, 5, 7))
    module = parser.parse_args().module
    if module == 5:
        module5()
        return
    if module == 7:
        module7()
        return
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
