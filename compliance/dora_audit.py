"""Lab 95: DORA operational resilience audit and ICT third-party register, from the live cluster.

Regulation (EU) 2022/2554 (DORA). A real central bank is outside DORA's list of financial entities (Art. 2);
Halcyon uses DORA as its benchmark, as a credit institution must. An explanation for the labs, not legal advice.

  uv run python -m compliance.dora_audit      (needs kubectl access to the cluster)
Writes docs/compliance/dora-audit.md: the third-party register (Art. 28) built from what really runs, and the
evidence for each DORA chapter, pointing at files in this project.
"""
import json
import subprocess
import tomllib
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path

REPORT = Path("docs/compliance/dora-audit.md")

# Who stands behind each source of software and models, and how Halcyon could carry on without them
PROVIDERS = {
    "registry.halcyon.local:5000": ("Halcyon (own registry, Lab 85)", "in-house", "-"),
    "docker.io": ("Docker Hub", "image source", "copies kept in the own registry (Lab 85)"),
    "quay.io": ("Red Hat Quay", "image source", "copies kept in the own registry (Lab 85)"),
    "ghcr.io": ("GitHub Container Registry", "image source", "copies kept in the own registry (Lab 85)"),
    "registry.k8s.io": ("Kubernetes project registry", "image source", "K3s air-gap image bundle (Lab 85)"),
}
OTHERS = [
    ("Meta (Llama 3.2 models via the Ollama library)", "AI models", "critical: every answer",
     "models stored on Halcyon's own disk (Lab 4); runs offline"),
    ("Python Package Index (PyPI) and the PyTorch index", "software packages", "build time only",
     "uv.lock pins every package by hash; a local mirror would remove the dependency"),
    ("GitHub (actions, releases of act, gitleaks, OPA, uv)", "build and CI tools", "build time only",
     "pinned versions and checksums; tools kept in ~/.local/bin"),
    ("MITRE (ATLAS data)", "threat catalogue", "reporting", "pinned copy in the project (Lab 93)"),
]
# DORA chapters and the evidence Halcyon keeps for each
EVIDENCE = [
    ("Ch. II Art. 8 identification", ["compliance/ai_systems.yaml", "docs/reports/atlas-lab-93.md"]),
    ("Ch. II Art. 9 protection and prevention", ["apps/gateway/guards", "policies", "attest/gate.py"]),
    ("Ch. II Art. 10 detection", ["observability/alerts", "apps/agent/tracing.py"]),
    ("Ch. II Art. 11-12 response, recovery, backup", ["compliance/drills/failover-lab-88.md", "compliance/archive.py"]),
    ("Ch. III Art. 17-19 incident classification and reporting", ["compliance/dora_classify.py"]),
    ("Ch. IV Art. 24-25 resilience testing", [".github/workflows/redteam.yml", "compliance/chaos.py",
                                               "docs/compliance/chaos-lab-95.md"]),
    ("Ch. V Art. 28 third-party register", ["compliance/dora_audit.py"]),
]


def images_in_cluster() -> dict[str, set[str]]:
    """Every image that runs right now, grouped by the registry it came from."""
    pods = json.loads(subprocess.run(["kubectl", "get", "pods", "-A", "-o", "json"], capture_output=True,
                                     text=True, check=True).stdout)
    by_registry = defaultdict(set)
    for pod in pods["items"]:
        for c in pod["spec"].get("containers", []) + pod["spec"].get("initContainers", []):
            image = c["image"]
            first = image.split("/")[0]
            registry = first if "." in first or ":" in first else "docker.io"
            by_registry[registry].add(f"{pod['metadata']['namespace']}: {image}")
    return by_registry


def main() -> None:
    registries = images_in_cluster()
    packages = len(tomllib.loads(Path("uv.lock").read_text(encoding="utf-8"))["package"])
    rows = []
    for registry, images in sorted(registries.items()):
        name, kind, exit_plan = PROVIDERS.get(registry, (registry, "image source", "to be assessed"))
        rows.append(f"| {name} | {kind}: {len(images)} running image(s) | runtime | {exit_plan} |")
    rows += [f"| {n} | {k} | {c} | {e} |" for n, k, c, e in OTHERS]
    evidence = [f"| {chapter} | {', '.join(files)} | {'ok' if all(Path(f).exists() for f in files) else 'MISSING'} |"
                for chapter, files in EVIDENCE]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join([
        "# DORA operational resilience audit (Lab 95)", "",
        f"Generated (UTC) {datetime.now(UTC):%Y-%m-%d %H:%M} from the live cluster and this project. "
        "Halcyon applies DORA (Regulation (EU) 2022/2554) as its benchmark. Not legal advice.", "",
        "## ICT third-party register (Art. 28)", "",
        "| Provider | What they supply | Depends on it at | Exit or fallback |", "|---|---|---|---|", *rows, "",
        f"Software packages pinned in `uv.lock`: {packages}.", "",
        "## Evidence by chapter", "", "| DORA | Evidence in this project | Status |", "|---|---|---|", *evidence, "",
        "## Images running now", "",
        *[f"- {line}" for images in registries.values() for line in sorted(images)], ""]), encoding="utf-8")
    for line in rows + evidence:
        print(line)
    print(f"Report: {REPORT}")


if __name__ == "__main__":
    main()
