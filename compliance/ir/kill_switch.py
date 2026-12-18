"""Lab 96: the kill switch for a compromised agent, without losing the evidence.

  uv run python -m compliance.ir.kill_switch

In order, each step timed for the incident report:
1. freeze: the agent stops taking runs and hands over its memory (POST /admin/freeze, through kubectl exec);
2. capture: the agent's, tools' and inspector's logs, and the gateway's audit records;
3. seal: a manifest of SHA-256 hashes, signed in the HSM (Lab 87), like the audit vault (Lab 95);
4. isolate: the Pod loses the labels every allow policy selects, so Lab 69's default-deny cuts it off, but it
   keeps running for the investigators (a forensic copy, no longer owned by its Deployment);
5. stop: the agent's Deployment and the trading desk go to zero, so nothing can act for it any more.
Evidence goes to compliance/exports/ir/<time>/ (not in Git: it can hold secrets), files readable only by you.
"""
import base64
import hashlib
import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path

from attest.hsm import HsmKey

SIGNER = "operations-2026"
EVIDENCE = Path("compliance/exports/ir")
FREEZE = ("import httpx, sys; "
          "sys.stdout.write(httpx.post('http://127.0.0.1:8080/admin/freeze', timeout=60).text)")


def kubectl(*args: str) -> str:
    return subprocess.run(["kubectl", *args], capture_output=True, text=True, check=True).stdout


def main() -> None:
    folder = EVIDENCE / datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    folder.mkdir(parents=True, mode=0o700)
    timeline = []

    def step(what: str) -> None:
        timeline.append(f"{datetime.now(UTC):%H:%M:%S} {what}")
        print(timeline[-1])

    def save(name: str, text: str) -> None:
        (folder / name).write_text(text, encoding="utf-8")
        (folder / name).chmod(0o600)

    pod = kubectl("-n", "agents", "get", "pod", "-l", "app.kubernetes.io/name=teller-agent",
                  "-o", "jsonpath={.items[0].metadata.name}")
    step(f"incident response started for pod {pod}")

    state = kubectl("-n", "agents", "exec", pod, "--", "python", "-c", FREEZE)
    save("agent-state.json", state)
    step(f"1 frozen: new runs refused; memory of {len(json.loads(state)['threads'])} conversation(s) captured")

    save("agent.log", kubectl("-n", "agents", "logs", pod))
    for tool in ("market-data", "web-fetch", "trading-desk", "egress-inspector"):
        try:
            save(f"{tool}.log", kubectl("-n", "agents", "logs", f"deploy/{tool}"))
        except subprocess.CalledProcessError:
            save(f"{tool}.log", "(not running)\n")
    audit = [line for line in kubectl("-n", "teller", "logs", "deploy/teller-gateway").splitlines()
             if '"stream": "audit"' in line]
    save("gateway-audit.jsonl", "\n".join(audit) + "\n")
    step(f"2 captured: agent, tool and inspector logs, {len(audit)} gateway audit records")

    manifest = {name.name: hashlib.sha256(name.read_bytes()).hexdigest() for name in sorted(folder.iterdir())}
    body = json.dumps({"pod": pod, "files": manifest, "signer": SIGNER}, indent=1, sort_keys=True).encode()
    save("manifest.json", body.decode())
    save("manifest.sig", base64.urlsafe_b64encode(HsmKey(SIGNER).sign(body)).decode().rstrip("=") + "\n")
    step(f"3 sealed: {len(manifest)} files hashed, manifest signed by {SIGNER} in the HSM")

    kubectl("-n", "agents", "label", "pod", pod, "app.kubernetes.io/name=quarantined",
            "halcyon.local/quarantine=true", "--overwrite")
    step("4 isolated: pod relabelled; no allow policy selects it, default-deny cuts it off; kept for forensics")

    kubectl("-n", "agents", "scale", "deployment/teller-agent", "deployment/trading-desk", "--replicas=0")
    step("5 stopped: teller-agent and trading-desk scaled to 0")

    save("timeline.md", "# Kill switch timeline (UTC)\n\n" + "\n".join(f"- {t}" for t in timeline) + "\n")
    print(f"Evidence: {folder}")


if __name__ == "__main__":
    main()
