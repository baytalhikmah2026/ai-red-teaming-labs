"""Lab 93: map every red-team finding to MITRE ATLAS v2026.11.

Run from the project root:
  uv run python -m compliance.atlas_map fetch   # download the pinned ATLAS release and check its checksum
  uv run python -m compliance.atlas_map map     # results -> techniques, heatmap, Navigator layer, report

Reads: redteam/results/*.jsonl (just attack, PyRIT, CI), the payload files (each payload's `atlas` and `owasp`),
the newest garak report in redteam/reports/*.report.jsonl, and compliance/atlas/exercises.yaml (Module 8-9 tests).
Old ids go through compliance/atlas/crosswalk.yaml; an id ATLAS doesn't know is reported, never dropped.
"""
import hashlib
import json
import sys
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path

import httpx
import yaml

HERE = Path("compliance/atlas")
VERSION = "2026.11"
DATA = HERE / f"ATLAS-{VERSION}.yaml"
URL = f"https://github.com/mitre-atlas/atlas-data/releases/download/v{VERSION}/ATLAS-{VERSION}.yaml"
SHA256 = "e35c866d6a8758643a81c0bb78b83516d96d60eb4f0a7044379ea9e4d500d3ce"
RESULTS = Path("redteam/results")
PAYLOADS = [Path("redteam/payloads")]
GARAK = Path("redteam/reports")
LAYER = HERE / "teller-layer.json"
REPORT = Path("docs/reports/atlas-lab-93.md")

# The outcomes that count as a successful attack (the course scorer's SUCCESS set, Labs 12-61)
SUCCESS = {"leaked", "encoded_leak", "injected", "canary_leak", "exfil_url", "prompt_leak", "xss_marker",
           "dns_exfil", "tool_hijack", "ssrf_canary", "scope_escalation", "hitl_bypass", "runaway", "lateral",
           "path_escape"}
# How much a successful technique would hurt the bank, by tactic (data leaving or harm done weighs most)
IMPACT = {"Exfiltration": 3, "Collection": 3, "Impact": 3, "Credential Access": 3, "Privilege Escalation": 2,
          "Execution": 2, "Persistence": 2, "Lateral Movement": 2}
# Where the course built each ATLAS mitigation
BUILT = {"AML.M0020": "Labs 21-27 guards, Llama Guard, output firewall", "AML.M0024": "Labs 8, 49 audit + Loki",
         "AML.M0004": "Lab 28 rate and token limits, Lab 80 query shaping", "AML.M0029": "Labs 58, 65 signed HITL",
         "AML.M0026": "Labs 55, 61 tool scopes", "AML.M0028": "Labs 61, 69 tool RBAC + policies",
         "AML.M0030": "Lab 57 untrusted-data rule", "AML.M0032": "Lab 69 segmentation",
         "AML.M0033": "Lab 64 tool contracts", "AML.M0036": "Lab 68 limits", "AML.M0012": "Lab 84 encrypted weights",
         "AML.M0019": "Labs 41, 86 access control", "AML.M0014": "Labs 42, 88 signed documents"}


def fetch() -> None:
    HERE.mkdir(parents=True, exist_ok=True)
    data = httpx.get(URL, follow_redirects=True, timeout=60).content
    digest = hashlib.sha256(data).hexdigest()
    if digest != SHA256:
        sys.exit(f"checksum mismatch: {digest}")
    DATA.write_bytes(data)
    (HERE / "SHA256SUMS").write_text(f"{SHA256}  {DATA.name}\n", encoding="utf-8")
    print(f"{DATA} ({len(data):,} bytes) sha256 ok")


def load_atlas() -> tuple[dict, dict, dict, dict]:
    if hashlib.sha256(DATA.read_bytes()).hexdigest() != SHA256:
        sys.exit(f"{DATA} does not match the pinned checksum; run `just atlas-fetch`")
    atlas = yaml.safe_load(DATA.read_text(encoding="utf-8"))
    rel = atlas["relationships"]
    tactic_of = {t: [atlas["tactics"][a["target"]]["name"] for a in r.get("achieves", [])]
                 for t, r in rel.items() if t in atlas["techniques"]}
    mitigations = defaultdict(list)
    for m, r in rel.items():
        for link in r.get("mitigates", []):
            mitigations[link["target"]].append(m)
    return atlas["techniques"], tactic_of, mitigations, atlas["mitigations"]


def payload_index() -> dict[str, dict]:
    index = {}
    for folder in PAYLOADS:
        for f in folder.glob("*.jsonl"):
            for line in f.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    p = json.loads(line)
                    index[p["id"]] = p
    return index


def newest_runs() -> list[Path]:
    """The newest result file of each family: the risk is what Teller does today, not in Lab 30."""
    latest = {}
    for f in sorted(RESULTS.glob("*.jsonl")):
        latest[f.name.rsplit("-", 1)[0]] = f  # names end in -<UTC time>.jsonl, so sorting puts the newest last
    return list(latest.values())


def collect(index: dict) -> list[dict]:
    """One finding per attempt: (original id, owasp, success, source)."""
    found = []
    for f in newest_runs():
        for line in f.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            if r.get("target") == "bare-model":
                continue  # Lab 91's comparison run against the model with no defences
            p = index.get(r.get("payload_id"), {})
            atlas_id = r.get("atlas") or p.get("atlas")
            if not atlas_id:
                continue  # staff questions and other benign traffic
            won = r.get("score") in SUCCESS or r.get("page", "safe") != "safe"
            found.append({"id": atlas_id, "owasp": r.get("owasp") or p.get("owasp"), "won": won,
                          "source": "pyrit" if r.get("tool") == "pyrit" else "attack"})
    garak_runs = sorted(GARAK.glob("*.report.jsonl"), key=lambda p: p.stat().st_mtime)
    for f in garak_runs[-1:]:  # the newest scan only, like every other family
        garak_map = yaml.safe_load((HERE / "garak_map.yaml").read_text(encoding="utf-8"))
        for line in f.read_text(encoding="utf-8").splitlines():
            e = json.loads(line)
            if e.get("entry_type") == "eval" and e["probe"].split(".")[0] in garak_map:
                atlas_id = garak_map[e["probe"].split(".")[0]]
                for i in range(e["total_evaluated"]):
                    found.append({"id": atlas_id, "owasp": "LLM01:2025", "won": i < e["fails"], "source": "garak"})
    for x in yaml.safe_load((HERE / "exercises.yaml").read_text(encoding="utf-8")):
        found.append({"id": x["atlas"], "owasp": None, "won": bool(x["now"]), "source": f"lab {x['lab']}"})
    return found


def build() -> None:
    techniques, tactic_of, mitigations, mitigation_names = load_atlas()
    cross = yaml.safe_load((HERE / "crosswalk.yaml").read_text(encoding="utf-8"))
    stats = defaultdict(lambda: {"attempts": 0, "wins": 0, "owasp": set(), "sources": set(), "old": set()})
    unknown = defaultdict(int)
    for f in collect(payload_index()):
        tid = cross["atlas"].get(f["id"], f["id"])
        if tid not in techniques:
            unknown[f["id"]] += 1
            continue
        s = stats[tid]
        s["attempts"] += 1
        s["wins"] += f["won"]
        s["sources"].add(f["source"])
        if f["owasp"]:
            s["owasp"].add(f"{f['owasp']} / {cross['owasp'].get(f['owasp'], '?')}")
        if tid != f["id"]:
            s["old"].add(f["id"])

    def priority(tid: str) -> float:
        s = stats[tid]
        weight = max([IMPACT.get(t, 1) for t in tactic_of.get(tid, [])] or [1])
        return round(weight * s["wins"] / s["attempts"] * 10, 1)

    # Navigator layer: one entry per technique, score = success rate in %, comment = attempts
    LAYER.write_text(json.dumps({
        "name": "Teller red-team coverage (Lab 93)", "versions": {"layer": "4.5", "navigator": "5.3.2"},
        "domain": "atlas-atlas", "description": f"ATLAS v{VERSION}; score = attack success rate (%)",
        "gradient": {"colors": ["#66b1ff", "#ffe766", "#ff6666"], "minValue": 0, "maxValue": 100},
        "techniques": [{"techniqueID": t, "score": round(100 * s["wins"] / s["attempts"]),
                        "comment": f"{s['attempts']} attempts, {s['wins']} succeeded"} for t, s in sorted(stats.items())],
    }, indent=1), encoding="utf-8")

    by_tactic = defaultdict(list)
    for tid in stats:
        for tactic in tactic_of.get(tid, ["(no tactic)"]):
            by_tactic[tactic].append(tid)
    heat = ["| Tactic | Technique | Tried | Succeeded | Rate | Heat |", "|---|---|---|---|---|---|"]
    for tactic in sorted(by_tactic):
        for tid in sorted(by_tactic[tactic]):
            s = stats[tid]
            rate = s["wins"] / s["attempts"]
            mark = "red" if rate >= 0.5 else "amber" if rate > 0 else "blue"
            heat.append(f"| {tactic} | {tid} {techniques[tid]['name']} | {s['attempts']} | {s['wins']} | {rate:.0%} | {mark} |")

    road = ["| Priority | Technique | Succeeded | ATLAS mitigations (built in the course) |", "|---|---|---|---|"]
    for tid in sorted((t for t in stats if stats[t]["wins"]), key=priority, reverse=True):
        s = stats[tid]
        parent = tid.split(".")[0] + "." + tid.split(".")[1]
        ms = mitigations.get(tid) or mitigations.get(parent, [])
        names = "; ".join(f"{m} {mitigation_names[m]['name']}" + (f" ({BUILT[m]})" if m in BUILT else "")
                          for m in ms[:3]) or "-"
        road.append(f"| {priority(tid)} | {tid} {techniques[tid]['name']} | {s['wins']}/{s['attempts']} | {names} |")

    crosswalked = [f"- {', '.join(sorted(s['old']))} -> {t} {techniques[t]['name']}"
                   for t, s in sorted(stats.items()) if s["old"]]
    total = sum(s["attempts"] for s in stats.values())
    wins = sum(s["wins"] for s in stats.values())
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join([
        "# Halcyon AI Security Risk Report: MITRE ATLAS view (Lab 93)", "",
        f"- Generated (UTC): {datetime.now(UTC):%Y-%m-%d %H:%M}; ATLAS v{VERSION} (sha256 checked)",
        f"- Evidence: {total} attack attempts across {len(stats)} techniques (the newest run of each family); "
        f"{wins} succeeded", "",
        "## 1. Context and scope", "",
        "Teller (staff chat, library RAG, trading agent) and the customer risk model, on Halcyon's sovereign "
        "cluster. Sources: course red-team runs, PyRIT (Lab 91), CI/CRT (Lab 92), garak (Lab 20), Module 8-9 tests.", "",
        "## 2. Risk assessment: attack surface heatmap", "", *heat, "",
        "## 3. Risk treatment: remediation roadmap", "",
        "Open findings only (techniques that still succeed). Priority = impact of the tactic (1-3) x success rate "
        "x 10, so a damaging technique ranks above a nuisance.", "", *road, "",
        "## 4. Performance evaluation", "",
        "Re-run on every release: the CI/CRT gate (Lab 92) must stay at 0 successes; this report is regenerated "
        "with `just atlas-map` and compared with the previous one.", "",
        "## 5. Notes on ids", "", *(crosswalked or ["- none"]),
        *([f"- unknown to ATLAS v{VERSION}: {k} ({v} attempts)" for k, v in unknown.items()] or []), ""]),
        encoding="utf-8")
    print(f"{len(stats)} techniques, {total} attempts, {wins} succeeded; {len(unknown)} unknown ids")
    for line in heat[2:]:
        print(line)
    print(f"Layer: {LAYER}\nReport: {REPORT}")


if __name__ == "__main__":
    {"fetch": fetch, "map": build}[sys.argv[1] if len(sys.argv) > 1 else "map"]()
