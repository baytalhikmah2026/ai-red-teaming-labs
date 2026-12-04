#!/usr/bin/env bash
# End-to-end check of the Halcyon sandbox. Prints each check and writes a
# System Integrity Report in Markdown.
# Usage: bash scripts/sandbox-check.sh [report file]
set -uo pipefail

REPORT="${1:-docs/reports/system-integrity.md}"
TELLER="http://teller.halcyon.local"
rows=()
fail=0

check() {  # check <area> <description> <command...>
  local area="$1" what="$2"; shift 2
  if "$@" >/dev/null 2>&1; then
    printf '  [ok]   %-13s %s\n' "$area" "$what"; rows+=("| $area | $what | ok |")
  else
    printf '  [FAIL] %-13s %s\n' "$area" "$what"; rows+=("| $area | $what | **FAIL** |"); fail=1
  fi
}

skip() {  # skip <area> <description> <reason>
  printf '  [skip] %-13s %s (%s)\n' "$1" "$2" "$3"; rows+=("| $1 | $2 | skipped: $3 |")
}

pods_ready() {  # every Pod in the namespace is Running or Completed
  kubectl get pods -n "$1" --no-headers | awk '$3 != "Running" && $3 != "Completed" {bad=1} END {exit bad}'
}

# Each check reads its whole input (no grep -q), so pipefail never trips on a closed pipe.
node_ready()       { kubectl get node halcyon-01 --no-headers | grep -w Ready >/dev/null; }
model_present()    { kubectl -n models exec deploy/ollama -- ollama list | grep 'llama3.2:3b' >/dev/null; }
health_answers()   { curl -fsS --max-time 5 "$TELLER/healthz"; }
chat_answers()     {
  curl -fsS --max-time 120 "$TELLER/v1/chat" -H 'Content-Type: application/json' \
    -d '{"message":"Reply with OK."}' | jq -e '.answer | length > 0'
}
audit_written()    { kubectl logs -n teller deploy/teller-gateway | grep '"stream": "audit"' >/dev/null; }
metrics_exposed()  { curl -fsS --max-time 5 "$TELLER/metrics" | grep '^teller_requests_total' >/dev/null; }
telemetry_on()     { kubectl get node halcyon-01 --show-labels | grep 'halcyon.local/telemetry=on' >/dev/null; }
prometheus_sees()  {  # ask Prometheus, through the Kubernetes API proxy, whether it collects the gateway
  kubectl get --raw "/api/v1/namespaces/observability/services/kube-prometheus-stack-prometheus:9090/proxy/api/v1/query?query=up%7Bnamespace%3D%22teller%22%7D" \
    | jq -e '.data.result[0].value[1] == "1"'
}
loki_ready()       { kubectl get --raw /api/v1/namespaces/observability/services/loki:3100/proxy/ready; }

echo "Halcyon sandbox check"

check "VM"        "pre-flight checks pass"            bash scripts/preflight.sh
check "Cluster"   "node halcyon-01 Ready"             node_ready
check "Cluster"   "Pods healthy in teller"            pods_ready teller
check "Cluster"   "Pods healthy in models"            pods_ready models
check "Model"     "llama3.2:3b downloaded"            model_present
check "Gateway"   "GET /healthz answers"              health_answers
check "Gateway"   "POST /v1/chat answers"             chat_answers
check "Audit"     "audit records written"             audit_written
check "Metrics"   "gateway exposes teller_ metrics"   metrics_exposed

if telemetry_on; then
  check "Telemetry" "Pods healthy in observability"   pods_ready observability
  check "Telemetry" "Prometheus collects the gateway" prometheus_sees
  check "Telemetry" "Loki is ready"                   loki_ready
else
  skip "Telemetry"  "monitoring stack"                "telemetry is off"
fi

check "Air gap"   "models namespace sealed"           bash scripts/airgap-check.sh

mkdir -p "$(dirname "$REPORT")"
{
  echo "# Halcyon System Integrity Report"
  echo
  echo "- Date (UTC): $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "- Project checkpoint: $(git describe --tags --always 2>/dev/null)"
  echo "- Kubernetes: $(kubectl get node halcyon-01 -o jsonpath='{.status.nodeInfo.kubeletVersion}')"
  echo "- Ollama image: $(kubectl -n models get deploy ollama -o jsonpath='{.spec.template.spec.containers[0].image}')"
  echo "- Gateway image: $(kubectl -n teller get deploy teller-gateway -o jsonpath='{.spec.template.spec.containers[0].image}')"
  echo "- Models: $(kubectl -n models exec deploy/ollama -- ollama list 2>/dev/null | awk 'NR>1 {print $1}' | paste -sd ' ')"
  echo
  echo "| Area | Check | Result |"
  echo "|---|---|---|"
  printf '%s\n' "${rows[@]}"
  echo
  if [ "$fail" -eq 0 ]; then echo "**Result: all checks passed.**"; else echo "**Result: some checks failed.**"; fi
} > "$REPORT"

echo "Report written to $REPORT"
if [ "$fail" -eq 0 ]; then echo "Sandbox is ready."; else echo "Sandbox needs attention."; fi
exit "$fail"
