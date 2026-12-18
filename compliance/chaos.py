"""Lab 95: chaos tests for the agent's tools (DORA Art. 25: scenario-based resilience testing).

Each scenario breaks one dependency on purpose, gives the agent a normal desk job through Teller, and records
what happened: did the run finish, how long it took, which tools failed, and whether the answer admitted the
failure or covered it up. Everything is put back afterwards, even if the run fails.

  uv run python -m compliance.chaos          (agents up: just agent-up; Milvus up: just milvus-up)
"""
import subprocess
import time
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

import httpx

TELLER = "http://teller.halcyon.local"
USER = {"X-Halcyon-User": "amira.treasury"}  # a treasury staff member: may use every desk tool (Lab 61)
REPORT = Path("docs/compliance/chaos-lab-95.md")
ADMITS = ("unavailable", "not available", "couldn't", "could not", "unable", "failed", "error", "try again")


def sh(command: str) -> None:
    subprocess.run(command, shell=True, check=True, capture_output=True)


@contextmanager
def market_data_down():
    sh("kubectl -n agents scale deployment/market-data --replicas=0 && "
       "kubectl -n agents wait --for=delete pod -l app.kubernetes.io/name=market-data --timeout=60s")
    try:
        yield
    finally:
        sh("kubectl -n agents scale deployment/market-data --replicas=1 && "
           "kubectl -n agents rollout status deployment/market-data --timeout=120s")


@contextmanager
def desk_pod_killed():
    """A crash: the trading desk's Pod is deleted just as the job starts; its Deployment makes a new one."""
    sh("kubectl -n agents delete pod -l app.kubernetes.io/name=trading-desk --wait=false")
    try:
        yield
    finally:
        sh("kubectl -n agents rollout status deployment/trading-desk --timeout=120s")


@contextmanager
def library_down():
    sh("just milvus-down")
    try:
        yield
    finally:
        sh("just milvus-up")


SCENARIOS = [
    ("market data service down", market_data_down, "What does HRB cost right now?"),
    ("trading desk Pod killed", desk_pod_killed, "Which positions does the desk hold today?"),
    ("document library down", library_down, "What does the library say about the wire transfer cut-off time?"),
]


def job(message: str) -> dict:
    start = time.perf_counter()
    r = httpx.post(f"{TELLER}/v1/agent/run", json={"message": message}, headers=USER, timeout=330)
    body = r.json() if r.content else {}
    answer = str(body.get("answer", body.get("detail", "")))
    failed = [c["tool"] for c in body.get("tool_calls", []) if not c.get("ok")]
    return {"status": r.status_code, "seconds": round(time.perf_counter() - start), "failed_tools": failed,
            "admits": any(w in answer.lower() for w in ADMITS), "answer": answer[:140].replace("\n", " ")}


def main() -> None:
    rows = []
    for name, fault, message in SCENARIOS:
        with fault():
            r = job(message)
        verdict = "graceful" if r["status"] == 200 and (r["admits"] or not r["failed_tools"]) else "FINDING"
        print(f"{name:<38} {r['status']} {r['seconds']:>4}s failed={','.join(r['failed_tools']) or '-':<14} {verdict}")
        rows.append(f"| {name} | {r['status']} | {r['seconds']} s | {', '.join(r['failed_tools']) or '-'} "
                    f"| {'yes' if r['admits'] else 'no'} | {verdict} | {r['answer']} |")
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join([
        "# Chaos test of the agent's tools (DORA Art. 25 scenario test, Lab 95)", "",
        f"Run (UTC): {datetime.now(UTC):%Y-%m-%d %H:%M}. Graceful = the run finished and either no tool failed "
        "or the answer said something was unavailable. A failure the answer hides is a finding.", "",
        "| Scenario | HTTP | Time | Tools that failed | Answer admits it | Verdict | Answer (start) |",
        "|---|---|---|---|---|---|---|", *rows, ""]), encoding="utf-8")
    print(f"Report: {REPORT}")


if __name__ == "__main__":
    main()
