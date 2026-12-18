#!/usr/bin/env bash
# Lab 87: start OpenBao with Halcyon's config, initialise it once, and give it its first secrets.
# With an HSM seal, `init` hands out RECOVERY keys (break-glass, for emergencies), not unseal keys:
# the HSM unseals OpenBao at every start. They and the root token stay in ~/.halcyon/openbao (yours only).
set -euo pipefail
DIR=$HOME/.halcyon/openbao
export BAO_ADDR=http://127.0.0.1:8200
sudo install -m 0644 platform/openbao/openbao.hcl /etc/openbao/openbao.hcl
printf 'BAO_HSM_PIN=%s\n' "$(cat "$HOME/.halcyon/hsm/openbao.pin")" | sudo tee /etc/openbao/openbao.env >/dev/null
sudo chown root:openbao /etc/openbao/openbao.env
sudo chmod 0640 /etc/openbao/openbao.env
sudo systemctl enable openbao
sudo systemctl restart openbao
sleep 5
mkdir -p "$DIR"
chmod 700 "$DIR"
if [ ! -f "$DIR/init.json" ]; then
  bao operator init -recovery-shares=3 -recovery-threshold=2 -format=json > "$DIR/init.json"
  chmod 600 "$DIR/init.json"
  sleep 3
  export BAO_TOKEN=$(jq -r .root_token "$DIR/init.json")
  bao secrets enable -path=secret kv-v2
  bao kv put -mount=secret halcyon/keycloak \
    admin-password="$(kubectl -n security get secret keycloak-admin -o jsonpath='{.data.password}' | base64 -d)"
  bao kv put -mount=secret halcyon/step-ca \
    password="$(kubectl -n security get secret step-ca-password -o jsonpath='{.data.password}' | base64 -d)"
fi
bao status | grep -E "Seal Type|Initialized|Sealed"
