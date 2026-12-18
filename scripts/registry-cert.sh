#!/usr/bin/env bash
# Lab 85: a TLS certificate for the registry from the bank's CA (step-ca, through `just ca-forward`), 90 days,
# and the CA certificate installed where Docker and K3s look for it on this node.
set -euo pipefail
PKI=$HOME/.halcyon/pki
IP=$(hostname -I | awk '{print $1}')
PASSWORD=$(mktemp)
trap 'rm -f "$PASSWORD"' EXIT
kubectl -n security get secret step-ca-password -o jsonpath='{.data.password}' | base64 -d > "$PASSWORD"
mkdir -p "$PKI/registry" "$HOME/halcyon-data/registry"
step ca certificate registry.halcyon.local "$PKI/registry/tls.crt" "$PKI/registry/tls.key" \
  --provisioner halcyon-admin --password-file "$PASSWORD" --san registry.halcyon.local --san "$IP" --force
chmod 600 "$PKI/registry/tls.key"
sudo install -D -m 0644 "$PKI/ca.crt" /etc/docker/certs.d/registry.halcyon.local:5000/ca.crt
sudo install -D -m 0644 "$PKI/ca.crt" /etc/rancher/k3s/halcyon-ca.crt
grep -q "registry.halcyon.local" /etc/hosts || echo "$IP registry.halcyon.local" | sudo tee -a /etc/hosts
step certificate inspect "$PKI/registry/tls.crt" --short
