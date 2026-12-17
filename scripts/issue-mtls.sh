#!/usr/bin/env bash
# Lab 63: short-lived certificates (24 hours) for mutual TLS between Teller's agent and its MCP tool servers,
# from the bank's own CA (step-ca, reached through `just ca-forward`, provisioner halcyon-mtls):
#   one server certificate per tool server (every name the agent may dial it by) -> Secret <server>-tls
#   one client certificate for the agent (CN teller-agent)                      -> Secret teller-agent-mtls
# Run again at any time to renew; the servers and the agent are restarted so they load the new files.
set -euo pipefail

PKI=$HOME/.halcyon/pki/mtls
PASSWORD=$(mktemp)
trap 'rm -f "$PASSWORD"' EXIT
kubectl -n security get secret step-ca-password -o jsonpath='{.data.password}' | base64 -d > "$PASSWORD"
mkdir -p "$PKI"
chmod 700 "$PKI"
cp "$(step path)/certs/root_ca.crt" "$PKI/ca.crt"

issue() {  # issue <name> [--san ...]
  step ca certificate "$1" "$PKI/$1.crt" "$PKI/$1.key" --provisioner halcyon-mtls --password-file "$PASSWORD" \
    --not-after 24h --force "${@:2}"
  chmod 600 "$PKI/$1.key"
}

secret() {  # secret <namespace> <secret name> <certificate name>
  kubectl -n "$1" create secret generic "$2" --from-file=tls.crt="$PKI/$3.crt" --from-file=tls.key="$PKI/$3.key" \
    --from-file=ca.crt="$PKI/ca.crt" --dry-run=client -o yaml | kubectl apply -f -
}

for server in market-data:agents web-fetch:agents trading-desk:agents shell:sandbox; do
  name=${server%%:*} ns=${server##*:}
  issue "$name" --san "$name" --san "$name.$ns.svc" --san "$name.$ns.svc.cluster.local" --san localhost --san 127.0.0.1
  secret "$ns" "$name-tls" "$name"
done
issue teller-agent
secret agents teller-agent-mtls teller-agent

# uvicorn reads its certificate once, at start: restart everything that uses one
kubectl -n agents rollout restart deployment
kubectl -n sandbox rollout restart deployment/shell
kubectl -n agents rollout status deployment --timeout=180s
kubectl -n sandbox rollout status deployment/shell --timeout=180s
step certificate inspect "$PKI/teller-agent.crt" --short
