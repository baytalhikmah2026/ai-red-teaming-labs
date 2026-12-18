"""Lab 88: knock on Teller's door once a second during the failover drill, and write down what happened.

Each line of compliance/drills/failover-lab-88.jsonl: the second, the HTTP status (or the error), how long it
took, and which node answered (the gateway's /healthz says, from Lab 88). The summary at the end is the drill's
evidence: when answers stopped, when they came back, and from where. Lab 95 (DORA) reads this file.

    python3 scripts/failover-probe.py --seconds 240 --token "$(just token amir.ops)"
    python3 scripts/failover-probe.py --report        (only rewrite the summary from the last timeline)
"""
import argparse
import json
import time
import urllib.error
import urllib.request
from pathlib import Path

URL = "http://teller.halcyon.local/healthz"
LOG = Path("compliance/drills/failover-lab-88.jsonl")
REPORT = LOG.with_suffix(".md")


def knock(url: str, token: str) -> dict:
    request = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"} if token else {})
    start = time.monotonic()
    try:
        with urllib.request.urlopen(request, timeout=2) as reply:
            body = json.loads(reply.read())
            return {"status": reply.status, "node": body.get("node", "?"), "ms": int((time.monotonic() - start) * 1000)}
    except urllib.error.HTTPError as exc:
        return {"status": exc.code, "node": None, "ms": int((time.monotonic() - start) * 1000)}
    except (urllib.error.URLError, TimeoutError) as exc:
        return {"status": "error", "node": None, "error": type(exc).__name__,
                "ms": int((time.monotonic() - start) * 1000)}


def report() -> str:
    """The drill's summary, from the timeline, for the DORA evidence file (Lab 95)."""
    lines = [json.loads(line) for line in LOG.read_text().splitlines()]
    failed = [r["t"] for r in lines if r["status"] != 200]
    before = sorted({r["node"] for r in lines[: failed[0]] if r["node"]}) if failed else []
    after = sorted({r["node"] for r in lines[failed[-1] + 1:] if r["node"]}) if failed else []
    text = "\n".join([
        "# Failover drill, Lab 88: region south stopped",
        "",
        "| | |",
        "|---|---|",
        f"| Probe | `GET /healthz` once a second for {len(lines)} s (timeline: `failover-lab-88.jsonl`) |",
        f"| Answered | {len(lines) - len(failed)} of {len(lines)} |",
        f"| First failure | {f'{failed[0]} s' if failed else 'none'} |",
        f"| Last failure | {f'{failed[-1]} s' if failed else 'none'} |",
        f"| Failed requests | {len(failed)} (outage window {failed[-1] - failed[0] + 1 if failed else 0} s) |",
        f"| Answered from before | {', '.join(before) or '-'} |",
        f"| Answered from after | {', '.join(after) or '-'} |",
        "",
        "What could not fail over in this cluster: the control plane and its database, Ollama (geofenced to",
        "halcyon-north, model disk on that node), Milvus, step-ca and OpenBao all live on halcyon-01.",
        "",
    ])
    REPORT.write_text(text)
    return text


def main() -> None:
    parser = argparse.ArgumentParser(description="Probe Teller once a second and record the timeline.")
    parser.add_argument("--seconds", type=int, default=240)
    parser.add_argument("--token", default="")
    parser.add_argument("--url", default=URL)
    parser.add_argument("--report", action="store_true", help="only rewrite the summary")
    args = parser.parse_args()
    if args.report:
        print(report())
        return
    LOG.parent.mkdir(parents=True, exist_ok=True)
    began = time.time()
    failures = []
    with LOG.open("w") as log:
        for second in range(args.seconds):
            result = {"t": second, **knock(args.url, args.token)}
            log.write(json.dumps(result) + "\n")
            if result["status"] != 200:
                failures.append(second)
            print(f"{second:>4}s  {result['status']}  {result.get('node') or result.get('error', '')}", flush=True)
            time.sleep(max(0.0, began + second + 1 - time.time()))
    answered = sum(1 for line in LOG.read_text().splitlines() if json.loads(line)["status"] == 200)
    print(f"answered {answered}/{args.seconds}; failed seconds: "
          f"{f'{failures[0]}..{failures[-1]} ({len(failures)} in total)' if failures else 'none'}")
    report()
    print(f"timeline {LOG}, summary {REPORT}")


if __name__ == "__main__":
    main()
