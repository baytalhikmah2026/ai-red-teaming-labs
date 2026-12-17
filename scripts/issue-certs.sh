#!/usr/bin/env bash
# Lab 48: ask the bank's own CA (step-ca, reached through `just ca-forward`) for three certificates, 90 days each:
#   ~/.halcyon/pki/milvus/   Milvus's server certificate (+ the CA, to check client certificates)
#   ~/.halcyon/pki/gateway/  Teller's client certificate (goes to the cluster as Secret teller-milvus-tls)
#   ~/.halcyon/pki/ingest/   the client certificate of the VM's own scripts (ingest, search, scan, ...)
# Run again to renew; then restart Milvus and Teller so they load the new files.
set -euo pipefail

PKI=$HOME/.halcyon/pki
PASSWORD=$(mktemp)
trap 'rm -f "$PASSWORD"' EXIT
kubectl -n security get secret step-ca-password -o jsonpath='{.data.password}' | base64 -d > "$PASSWORD"

mkdir -p "$PKI"/{milvus,gateway,ingest}
chmod 700 "$PKI"
cp "$(step path)/certs/root_ca.crt" "$PKI/ca.crt"

issue() {  # issue <name in the certificate> <file prefix> [--san ...]
  step ca certificate "$1" "$2.crt" "$2.key" --provisioner halcyon-admin --password-file "$PASSWORD" --force "${@:3}"
}

# Milvus: every name a client may dial it by. Milvus runs as user 999 in its container, so its files belong to 999.
issue milvus "$PKI/milvus/new" --san localhost --san 127.0.0.1 --san 10.42.0.1 \
  --san milvus --san milvus.teller.svc --san milvus.teller.svc.cluster.local
sudo install -o 999 -g 999 -m 0444 "$PKI/milvus/new.crt" "$PKI/milvus/server.crt"
sudo install -o 999 -g 999 -m 0400 "$PKI/milvus/new.key" "$PKI/milvus/server.key"
rm -f "$PKI/milvus/new.crt" "$PKI/milvus/new.key"
sudo install -o 999 -g 999 -m 0444 "$PKI/ca.crt" "$PKI/milvus/ca.crt"

issue teller-gateway "$PKI/gateway/client"
issue halcyon-ingest "$PKI/ingest/client"
chmod 600 "$PKI"/gateway/client.key "$PKI"/ingest/client.key

kubectl -n teller create secret generic teller-milvus-tls --from-file=tls.crt="$PKI/gateway/client.crt" \
  --from-file=tls.key="$PKI/gateway/client.key" --from-file=ca.crt="$PKI/ca.crt" \
  --dry-run=client -o yaml | kubectl apply -f -
step certificate inspect "$PKI/milvus/server.crt" --short
