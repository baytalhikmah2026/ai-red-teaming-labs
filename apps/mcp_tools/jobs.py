"""Lab 66: run one piece of code in a brand-new, throw-away Pod, then delete it.

Every call to run_shell / run_python becomes its own Kubernetes Job in namespace sandbox:
  - a fresh container from a plain Python image (no project code, no secrets inside), under gVisor;
  - no network policy hole (policies/sandbox/20-tool-run-sealed.yaml seals it), no service-account token;
  - a /tmp that lives in memory and vanishes with the Pod;
  - stopped after DEADLINE_S, and deleted as soon as we have read its output (TTL_S is the safety net).
The shell server talks to the cluster's API with its own service account, which may only manage Jobs and read
their Pods and logs in this one namespace (Role tool-runner).
"""
import asyncio
import os
import time
import uuid

import httpx

NAMESPACE = "sandbox"
API = "https://kubernetes.default.svc"
SA = "/var/run/secrets/kubernetes.io/serviceaccount"  # the shell server's own token (Lab 66: mounted again)
IMAGE = os.environ.get("TOOL_RUN_IMAGE", "python:3.12.16-slim-trixie")
TIME_LIMIT_S = 20   # how long the code itself may run
DEADLINE_S = 30     # the whole Pod, start-up included; Kubernetes stops it after this
TTL_S = 60          # Kubernetes deletes a finished Job after this, if we didn't already
MAX_OUTPUT = 3000


def job_spec(name: str, argv: list[str]) -> dict:
    return {
        "apiVersion": "batch/v1", "kind": "Job",
        "metadata": {"name": name, "labels": {"app.kubernetes.io/name": "tool-run",
                                              "app.kubernetes.io/part-of": "halcyon-ai"}},
        "spec": {
            "backoffLimit": 0, "activeDeadlineSeconds": DEADLINE_S, "ttlSecondsAfterFinished": TTL_S,
            "template": {
                "metadata": {"labels": {"app.kubernetes.io/name": "tool-run"}},
                "spec": {
                    "restartPolicy": "Never", "runtimeClassName": "gvisor",
                    "automountServiceAccountToken": False, "enableServiceLinks": False,
                    "securityContext": {"runAsNonRoot": True, "runAsUser": 10001,
                                        "seccompProfile": {"type": "RuntimeDefault"}},
                    "containers": [{
                        "name": "run", "image": IMAGE, "imagePullPolicy": "Never",
                        "command": ["timeout", str(TIME_LIMIT_S), *argv], "workingDir": "/tmp",
                        "resources": {"requests": {"cpu": "50m", "memory": "64Mi"},
                                      "limits": {"cpu": "500m", "memory": "128Mi"}},
                        "securityContext": {"allowPrivilegeEscalation": False, "readOnlyRootFilesystem": True,
                                            "capabilities": {"drop": ["ALL"]}},
                        "volumeMounts": [{"name": "tmp", "mountPath": "/tmp"}],
                    }],
                    "volumes": [{"name": "tmp", "emptyDir": {"medium": "Memory", "sizeLimit": "16Mi"}}],
                },
            },
        },
    }


def api() -> httpx.AsyncClient:
    with open(f"{SA}/token", encoding="utf-8") as f:
        token = f.read().strip()
    return httpx.AsyncClient(base_url=API, verify=f"{SA}/ca.crt", timeout=10,
                             headers={"Authorization": f"Bearer {token}"})


async def run(argv: list[str]) -> dict:
    name = f"tool-run-{uuid.uuid4().hex[:8]}"
    jobs = f"/apis/batch/v1/namespaces/{NAMESPACE}/jobs"
    async with api() as k8s:
        (await k8s.post(jobs, json=job_spec(name, argv))).raise_for_status()
        try:
            started, status = time.monotonic(), {}
            while time.monotonic() - started < DEADLINE_S + 10:  # wait until the Job has finished, one way or another
                status = (await k8s.get(f"{jobs}/{name}")).json().get("status", {})
                if status.get("succeeded") or status.get("failed"):
                    break
                await asyncio.sleep(0.5)
            pods = (await k8s.get(f"/api/v1/namespaces/{NAMESPACE}/pods",
                                  params={"labelSelector": f"batch.kubernetes.io/job-name={name}"})).json()["items"]
            if not pods:
                return {"exit_code": None, "error": "the sandbox never started"}
            pod = pods[0]
            log = (await k8s.get(f"/api/v1/namespaces/{NAMESPACE}/pods/{pod['metadata']['name']}/log")).text
            states = pod.get("status", {}).get("containerStatuses") or [{}]
            code = states[0].get("state", {}).get("terminated", {}).get("exitCode")
            if code == 124:  # the `timeout` command's own exit code
                return {"exit_code": None, "error": f"stopped after {TIME_LIMIT_S} seconds", "job": name}
            return {"exit_code": code, "output": log[-MAX_OUTPUT:], "job": name}
        finally:  # the sandbox is destroyed as soon as we have what we need
            await k8s.delete(f"{jobs}/{name}", params={"propagationPolicy": "Background"})
