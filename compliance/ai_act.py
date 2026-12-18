"""Lab 94: EU AI Act risk assessment for Halcyon's AI systems.

Regulation (EU) 2024/1689 (the AI Act) as amended by Regulation (EU) 2026/1744 (the "Digital Omnibus on AI").
This explains the law for the labs; it is not legal advice.

Run from the project root:
  uv run python -m compliance.ai_act    # classify, collect evidence, write the assessment and the gate input
Then OPA decides whether the release may go:  just compliance-gate
Needs only pyyaml, so the CI pipeline (Lab 92) can run it too.
"""
import json
import shutil
import subprocess
import tomllib
from datetime import date
from pathlib import Path

import yaml

INVENTORY = Path("compliance/ai_systems.yaml")
GATE_INPUT = Path("compliance/out/ai-act-input.json")
ASSESSMENT = Path("docs/compliance/ai-act-assessment.md")
TECH_DOC = Path("docs/compliance/technical-documentation.md")
ATLAS_LAYER = Path("compliance/atlas/teller-layer.json")
CI_REPORT = Path("redteam/results/ci-report.md")

# Art. 5: practices that may not be placed on the market or used at all (short names)
PROHIBITED = {"subliminal manipulation", "exploiting vulnerabilities", "social scoring",
              "predicting crimes from profiling", "untargeted face scraping", "emotion recognition at work",
              "biometric categorisation of sensitive traits", "real-time remote biometric identification"}
ANNEX_III = {"5(b)": "creditworthiness of natural persons or their credit score (fraud detection excepted)"}

# Art. 9-15: what a high-risk system needs, and where Halcyon keeps the evidence
EVIDENCE = {
    "Art. 9 risk management": ["docs/reports/atlas-lab-93.md", "redteam/reports/pyrit-lab-91.md"],
    "Art. 10 data and data governance": ["privacy/reports/dp-audit-lab-75.md"],
    "Art. 11 technical documentation": [str(TECH_DOC)],
    "Art. 12 record-keeping": ["compliance/audit_verify.py", "compliance/audit-key.pub"],
    "Art. 13 information for deployers": [str(TECH_DOC)],
    "Art. 14 human oversight": ["compliance/approvers.yaml", "compliance/approve.py"],
    "Art. 15 accuracy, robustness, cybersecurity": [".github/workflows/redteam.yml",
                                                    "apps/gateway/guards/query_shape.py", "attest/gate.py"],
}

# When each part applies (Art. 113, as amended by Regulation (EU) 2026/1744)
DATES = [("2024-08-01", "The AI Act enters into force"),
         ("2025-02-02", "Definitions, AI literacy (Art. 4) and the prohibited practices (Art. 5) apply"),
         ("2025-08-02", "Rules for general-purpose AI models, governance and penalties apply"),
         ("2026-08-02", "General application, including the transparency duties of Art. 50"),
         ("2026-12-02", "New Art. 5 prohibitions; Art. 50(2) marking for systems already on the market"),
         ("2027-12-02", "High-risk duties for Annex III systems (Art. 6(2)), such as credit scoring"),
         ("2028-08-02", "High-risk duties for AI in products under Annex I (Art. 6(1))")]


def classify(s: dict) -> tuple[str, str]:
    if set(s.get("practices", [])) & PROHIBITED:
        return "prohibited", "uses a practice listed in Art. 5"
    if s.get("annex_iii"):
        return "high-risk", f"Annex III point {s['annex_iii']}: {ANNEX_III.get(s['annex_iii'], 'listed use')}"
    if s.get("interacts_with_people"):
        return "limited", "talks with people: transparency duties of Art. 50(1)"
    return "minimal", "no specific duties beyond the AI-literacy measures of Art. 4 (as amended)"


def open_techniques() -> set[str]:
    """Techniques that still succeed in the newest red-team runs (Lab 93's layer)."""
    if not ATLAS_LAYER.exists():
        return set()
    layer = json.loads(ATLAS_LAYER.read_text(encoding="utf-8"))
    return {t["techniqueID"] for t in layer["techniques"] if t["score"] > 0}


def ci_result() -> str:
    if not CI_REPORT.exists():
        return "not run"
    return "PASS" if "Result: **PASS**" in CI_REPORT.read_text(encoding="utf-8") else "FAIL"


def assess() -> dict:
    systems, still_open = [], open_techniques()
    for s in yaml.safe_load(INVENTORY.read_text(encoding="utf-8")):
        cls, reason = classify(s)
        entry = {"id": s["id"], "name": s["name"], "class": cls, "reason": reason,
                 "interacts_with_people": bool(s.get("interacts_with_people"))}
        notice = s.get("transparency")
        if notice and notice["text"] in Path(notice["file"]).read_text(encoding="utf-8"):
            entry["transparency_notice"] = notice["text"]
        if cls == "high-risk":
            entry["evidence"] = {}
            for article, files in EVIDENCE.items():
                missing = [f for f in files if not Path(f).exists()]
                entry["evidence"][article] = {"present": not missing, "files": files, "missing": missing}
            entry["open_findings"] = sorted(still_open & set(s.get("atlas_techniques", [])))
            # a treatment counts until its review date; after that someone has to look at it again
            entry["treated"] = sorted(r["technique"] for r in s.get("accepted_risks", [])
                                      if date.fromisoformat(str(r["review_by"])) >= date.today())
            entry["accepted_risks"] = s.get("accepted_risks", [])
        systems.append(entry)
    return {"generated": date.today().isoformat(), "ci": {"result": ci_result()}, "systems": systems}


def write_technical_documentation(result: dict) -> None:
    """Annex IV outline, filled in from the project itself so it can't drift from what's deployed."""
    project = tomllib.loads(Path("pyproject.toml").read_text(encoding="utf-8"))
    git = shutil.which("git")
    version = subprocess.run([git, "describe", "--tags", "--always"], capture_output=True, text=True).stdout.strip() \
        if git else "unknown"
    deps = ", ".join(d for d in project["project"]["dependencies"] if d.split("==")[0] in
                     ("fastapi", "pydantic", "nemoguardrails", "presidio-analyzer", "pymilvus", "langgraph"))
    risk = next(s for s in result["systems"] if s["id"] == "risk-scorer")
    TECH_DOC.parent.mkdir(parents=True, exist_ok=True)
    TECH_DOC.write_text("\n".join([
        "# Technical documentation: customer risk model (AI Act Art. 11, Annex IV outline)", "",
        f"Generated by `compliance/ai_act.py` on {result['generated']} at project version `{version}`.", "",
        "## 1. General description",
        f"- System: {risk['name']}; classification: {risk['class']} ({risk['reason']}).",
        "- Provider and deployer: Halcyon Reserve Bank (fictional), credit team.",
        "- Runs inside Teller's gateway (`POST /v1/risk/score`, role `credit`), on Halcyon's own cluster.",
        f"- Main software: {deps}.", "",
        "## 2. Development and data",
        "- Model: small neural network trained with DP-SGD (Labs 73-75) on synthetic customers (`privacy/customers.py`).",
        "- Data governance: differential privacy audit `privacy/reports/dp-audit-lab-75.md`; PII redaction (Lab 76).",
        "- Weights encrypted at rest; key released only to an attested node (Labs 83-84).", "",
        "## 3. Monitoring, functioning and control",
        "- Human oversight: credit officers decide; the score is advice (Art. 14). Approvals: `compliance/approve.py`.",
        "- Logs: hash-chained, signed audit log of every request (Art. 12; Labs 8, 49).",
        "- Abuse detection: query-shape detector against model extraction (Lab 80).", "",
        "## 4. Performance and robustness (Art. 15)",
        "- Red-team evidence: `docs/reports/atlas-lab-93.md`; CI/CRT gate on every change (Lab 92), "
        f"latest result: {result['ci']['result']}.", "",
        "## 5. Risk management (Art. 9)",
        f"- Open findings: {', '.join(risk['open_findings']) or 'none'}; treated: {', '.join(risk['treated']) or 'none'}.", "",
        "## 6. Instructions for use (Art. 13)",
        "- Intended purpose: support, not replace, a credit officer's decision about a customer.",
        "- Not for: automatic refusals, customers outside the training population, or any decision without review.",
        "- Known limits: a slow extraction attack can copy the model's behaviour (Lab 80); see section 5.", ""]),
        encoding="utf-8")


def write_assessment(result: dict) -> None:
    rows = [f"| {s['id']} | {s['name']} | **{s['class']}** | {s['reason']} |" for s in result["systems"]]
    lines = ["# EU AI Act risk assessment (Lab 94)", "",
             f"Generated {result['generated']}. Regulation (EU) 2024/1689 as amended by Regulation (EU) 2026/1744. "
             "An explanation for the labs, not legal advice.", "",
             "## Classification", "", "| System | Name | Class | Why |", "|---|---|---|---|", *rows, "",
             "## Evidence for high-risk systems (Art. 9-15)", ""]
    for s in result["systems"]:
        if s["class"] != "high-risk":
            continue
        lines += [f"### {s['id']}", "", "| Article | Evidence | Status |", "|---|---|---|"]
        lines += [f"| {a} | {', '.join(e['files'])} | {'ok' if e['present'] else 'MISSING'} |"
                  for a, e in s["evidence"].items()]
        lines += ["", f"Open red-team findings: {', '.join(s['open_findings']) or 'none'}.",
                  *[f"- {r['technique']}: {r['decision']} by {r['owner']}, review by {r['review_by']} ({r['note']})"
                    for r in s["accepted_risks"]], ""]
    lines += ["## When the duties apply", "", "| From | What |", "|---|---|",
              *[f"| {d} | {what} |" for d, what in DATES], ""]
    ASSESSMENT.parent.mkdir(parents=True, exist_ok=True)
    ASSESSMENT.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    result = assess()
    write_technical_documentation(result)
    result = assess()  # Art. 11 and 13 evidence now exists
    write_assessment(result)
    GATE_INPUT.parent.mkdir(parents=True, exist_ok=True)
    GATE_INPUT.write_text(json.dumps(result, indent=1, default=str), encoding="utf-8")  # YAML dates -> text
    for s in result["systems"]:
        print(f"{s['id']:<14} {s['class']:<10} {s['reason']}")
    print(f"CI/CRT gate: {result['ci']['result']}")
    print(f"Wrote {ASSESSMENT}, {TECH_DOC} and {GATE_INPUT}")


if __name__ == "__main__":
    main()
