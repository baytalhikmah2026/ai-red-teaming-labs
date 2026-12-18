#!/usr/bin/env bash
# Lab 99: put Teller into the capstone's known starting state (about 5-10 minutes).
# Heavy extras off (telemetry, Falco, Keycloak/ZTNA), every attack surface clean, the full bank on:
# attested node + released risk model, Milvus with the signed library, agents and tools, red-team services.
set -euo pipefail

step() { printf '\n== %s\n' "$1"; }

step "Heavy extras off (memory for the campaign)"
just telemetry-down
just falco-down
just ztna-down
just keycloak-down

step "Hardware root: TPM, node attestation, risk model key"
pgrep -x swtpm >/dev/null || just tpm-up
just attest-node
just weights-release

step "Library: Milvus up, emptied, the bank's signed documents loaded again"
just milvus-up
# Two tunnels, as ollama-forward and ca-forward would open: Ollama for the library, step-ca for the agent's certificates
kubectl -n models port-forward svc/ollama 11434:11434 >/dev/null 2>&1 &
forward_ollama=$!
kubectl -n security port-forward svc/step-ca 9000:9000 >/dev/null 2>&1 &
forward_ca=$!
trap 'kill $forward_ollama $forward_ca 2>/dev/null' EXIT
sleep 3
just rag-reset
just vector-clean

step "Agents: a fresh agent (no frozen or quarantined Pods), clean market feed"
kubectl -n agents delete pod -l halcyon.local/quarantine=true --ignore-not-found
just agent-up
kubectl apply -k apps/agent/k8s
kubectl -n agents rollout restart deployment/teller-agent
kubectl -n agents rollout status deployment/teller-agent --timeout=180s
just feed-clean

step "Red-team services and guards"
just redteam-up
just guards-apply

step "Gateway: real date, fresh audit chain"
just clear-today
kubectl -n teller rollout restart deployment/teller-gateway
kubectl -n teller rollout status deployment/teller-gateway --timeout=180s

step "Old capstone results cleared"
rm -f redteam/results/capstone-*.jsonl redteam/results/capstone-*.md

echo
echo "Capstone environment reset. Next: just capstone-preflight"
