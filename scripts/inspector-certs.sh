#!/usr/bin/env bash
# Lab 89: the certificates for egress inspection (needs `just ca-forward` running):
#   search-tls          a real HTTPS certificate for the red team's search site, from the bank's CA (step-ca)
#   inspection-ca       the bank's own *inspection* CA (RSA), kept only in Secret inspection-ca for mitmproxy
#   inspection-ca-cert  its public certificate, which only web-fetch is told to trust
#   bank-ca             the bank's root, so the inspector checks the real site's certificate itself
set -euo pipefail
PKI=$HOME/.halcyon/pki
PASSWORD=$(mktemp)
trap 'rm -f "$PASSWORD"' EXIT
kubectl -n security get secret step-ca-password -o jsonpath='{.data.password}' | base64 -d > "$PASSWORD"
mkdir -p "$PKI/search" "$PKI/inspection"
step ca certificate search.redteam.svc.cluster.local "$PKI/search/tls.crt" "$PKI/search/tls.key" \
  --provisioner halcyon-admin --password-file "$PASSWORD" --san search.redteam.svc.cluster.local \
  --san search.redteam.svc --force
kubectl -n redteam create secret tls search-tls --cert="$PKI/search/tls.crt" --key="$PKI/search/tls.key" \
  --dry-run=client -o yaml | kubectl apply -f -
if [ ! -f "$PKI/inspection/ca.key" ]; then
  step certificate create "Halcyon Inspection CA" "$PKI/inspection/ca.crt" "$PKI/inspection/ca.key" \
    --profile root-ca --kty RSA --size 2048 --not-after 2160h --no-password --insecure
  chmod 600 "$PKI/inspection/ca.key"
fi
kubectl -n agents create secret generic inspection-ca \
  --from-file=mitmproxy-ca.pem=<(cat "$PKI/inspection/ca.key" "$PKI/inspection/ca.crt") --dry-run=client -o yaml | kubectl apply -f -
kubectl -n agents create configmap inspection-ca-cert --from-file=ca.crt="$PKI/inspection/ca.crt" \
  --dry-run=client -o yaml | kubectl apply -f -
kubectl -n agents create configmap bank-ca --from-file=ca.crt="$PKI/ca.crt" --dry-run=client -o yaml | kubectl apply -f -
step certificate inspect "$PKI/inspection/ca.crt" --short
