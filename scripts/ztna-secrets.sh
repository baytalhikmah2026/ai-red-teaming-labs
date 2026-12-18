#!/usr/bin/env bash
# Lab 86: give Keycloak's staff their passwords and oauth2-proxy its secrets. Nothing here goes into Git:
# passwords are kept in ~/.halcyon/keycloak (yours only), secrets only in Kubernetes Secrets.
# Run after every Keycloak start (development mode re-imports the realm and forgets them).
set -euo pipefail
DIR=$HOME/.halcyon/keycloak
mkdir -p "$DIR"
chmod 700 "$DIR"
ADMIN_PASSWORD=$(kubectl -n security get secret keycloak-admin -o jsonpath='{.data.password}' | base64 -d)
kcadm() { kubectl -n security exec deploy/keycloak -- /opt/keycloak/bin/kcadm.sh "$@" --config /tmp/kcadm.config; }
kcadm config credentials --server http://localhost:8080 --realm master --user admin --password "$ADMIN_PASSWORD" >/dev/null
for user in amir.ops amira.treasury nadia.itops omar.credit visitor.byod; do
  [ -f "$DIR/$user.password" ] || (openssl rand -base64 18 | tr -d "\n" > "$DIR/$user.password" && chmod 600 "$DIR/$user.password")
  kcadm set-password -r halcyon --username "$user" --new-password "$(cat "$DIR/$user.password")"
done
CLIENT=$(kcadm get clients -r halcyon -q clientId=teller-web --fields id --format csv --noquotes)
SECRET=$(kcadm get "clients/$CLIENT/client-secret" -r halcyon --fields value --format csv --noquotes)
kubectl -n teller create secret generic oauth2-proxy --from-literal=client-secret="$SECRET" \
  --from-literal=cookie-secret="$(openssl rand -base64 32 | tr '+/' '-_')" --dry-run=client -o yaml | kubectl apply -f -
# A running proxy reads its secrets only at start: restart it so it picks up the new ones
if kubectl -n teller get deployment oauth2-proxy >/dev/null 2>&1; then
  kubectl -n teller rollout restart deployment/oauth2-proxy
fi
echo "passwords set for 5 staff accounts (in $DIR); oauth2-proxy secret updated"
