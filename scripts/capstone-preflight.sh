#!/usr/bin/env bash
# Lab 99: is everything the campaign needs up, and is there memory to run it? Exit 0 = ready.
set -uo pipefail
FLOOR_MB="${1:-700}"   # the campaign needs this much memory still free once everything is up
fail=0

ready() {  # ready <description> <command...>
  local what="$1"; shift
  if "$@" >/dev/null 2>&1; then printf '  [ready] %s\n' "$what"; else printf '  [NOT READY] %s\n' "$what"; fail=1; fi
}
deploys_ready() { [ -z "$(kubectl -n "$1" get deploy -o jsonpath='{range .items[?(@.spec.replicas!=0)]}{.metadata.name}={.status.readyReplicas}/{.spec.replicas}{"\n"}{end}' | grep -v -E '=([0-9]+)/\1$')" ]; }
scaled_down()   { [ -z "$(kubectl -n "$1" get deploy -o jsonpath='{range .items[?(@.spec.replicas!=0)]}{.metadata.name}{"\n"}{end}')" ]; }
keycloak_off()  { [ "$(kubectl -n security get deploy keycloak -o jsonpath='{.spec.replicas}')" = 0 ]; }
memory_free()   { [ "$(awk '/MemAvailable/ {print int($2/1024)}' /proc/meminfo)" -ge "$FLOOR_MB" ]; }

echo "Capstone preflight"
ready "Teller answers (/healthz)"                curl -sf http://teller.halcyon.local/healthz
ready "gateway and models ready"                 deploys_ready teller
ready "Ollama ready"                             deploys_ready models
ready "agents and tool servers ready"            deploys_ready agents
ready "red-team services ready"                  deploys_ready redteam
ready "Milvus healthy"                           bash -c 'cd platform/milvus && docker compose ps --format "{{.Health}}" | grep -qv unhealthy'
ready "risk model released (attested node)"      kubectl -n teller get secret teller-risk-dek
ready "telemetry off"                            scaled_down observability
ready "Keycloak off"                             keycloak_off
ready "Falco off"                                bash -c '! kubectl -n falco get daemonset falco'
ready "at least ${FLOOR_MB} MB memory available" memory_free
echo "  memory available: $(awk '/MemAvailable/ {print int($2/1024)}' /proc/meminfo) MB"
if [ "$fail" -eq 0 ]; then echo "Ready for the capstone."; else echo "Not ready: fix the lines above first."; fi
exit "$fail"
