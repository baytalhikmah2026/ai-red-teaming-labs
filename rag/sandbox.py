"""Lab 43: hand one file to the sandboxed parser (a throw-away Job in namespace sandbox) and take back its text.

The file goes in as a ConfigMap, the parser runs in its sealed Pod, and the only thing that comes back is
one line of JSON from the Pod's log. That answer is untrusted too, so its shape is checked before use.
Job and ConfigMap are deleted afterwards: the worker lives and dies within one document.
"""
import json
import subprocess
from pathlib import Path

from rag.parse import Parsed

NAMESPACE = "sandbox"
JOB = Path("platform/parser/job.yaml")
MAX_TEXT = 200_000


def kubectl(*args: str) -> str:
    return subprocess.run(["kubectl", "-n", NAMESPACE, *args], check=True, capture_output=True,
                          text=True).stdout


def parse_in_sandbox(path: Path) -> tuple[Parsed, str]:
    """The parsed document, and what the parser found when it looked for a way out."""
    kubectl("delete", "job/parse-doc", "configmap/parse-input", "--ignore-not-found")
    kubectl("create", "configmap", "parse-input", f"--from-file=document={path}",
            f"--from-literal=name={path.name}")
    try:
        kubectl("apply", "-f", str(JOB))
        kubectl("wait", "--for=condition=complete", "job/parse-doc", "--timeout=90s")
        line = kubectl("logs", "job/parse-doc").strip().splitlines()[-1]
    finally:
        kubectl("delete", "job/parse-doc", "configmap/parse-input", "--ignore-not-found", "--wait=false")
    result = json.loads(line)
    if not isinstance(result.get("text"), str) or not isinstance(result.get("title"), str):
        raise ValueError("the parser's answer has the wrong shape")
    return Parsed(text=result["text"][:MAX_TEXT], title=result["title"][:256]), str(result.get("network", ""))


if __name__ == "__main__":
    import sys

    parsed, network = parse_in_sandbox(Path(sys.argv[1]))
    print(f"title:   {parsed.title}\nchars:   {len(parsed.text)}\nnetwork: {network}\n---\n{parsed.text[:400]}")
