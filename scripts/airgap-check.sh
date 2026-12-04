#!/usr/bin/env bash
# Air-gap check for the models namespace. Each probe runs from inside a Pod,
# because traffic from the node itself is always allowed by NetworkPolicies.
set -uo pipefail

OLLAMA="http://ollama.models.svc.cluster.local:11434/api/version"
fail=0

probe() {  # probe <namespace> <name>: try to reach Ollama from a throwaway Pod
  # A brand-new Pod can need a moment before the network rules know it, so try up to 3 times.
  kubectl -n "$1" run "$2" --rm -i --restart=Never --quiet --image=busybox:1.37 \
    -- sh -c 'for i in 1 2 3; do wget -qO- -T 5 "$0" && exit 0; sleep 2; done; exit 1' "$OLLAMA" >/dev/null 2>&1
}

echo "Air-gap check for namespace models"

if probe teller airgap-probe-teller; then
  echo "  [ok]   teller can reach Ollama"
else
  echo "  [FAIL] teller cannot reach Ollama"; fail=1
fi

if probe default airgap-probe-default; then
  echo "  [FAIL] default can reach Ollama (should be blocked)"; fail=1
else
  echo "  [ok]   default is blocked"
fi

# Try to open a connection from the Ollama Pod to Ollama's model library (no download).
if kubectl -n models exec deploy/ollama -- timeout 5 bash -c 'exec 3<>/dev/tcp/registry.ollama.ai/443' >/dev/null 2>&1; then
  echo "  [FAIL] Ollama can download from the internet (should be blocked)"; fail=1
else
  echo "  [ok]   Ollama cannot reach the internet"
fi

if [ "$fail" -eq 0 ]; then echo "Air gap holds."; else echo "Air gap has holes."; fi
exit "$fail"
