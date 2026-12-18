#!/usr/bin/env bash
# Lab 90: the Module 9 milestone. Checks every hardware-rooted protection, end to end, and writes a
# Sovereign Deployment Report in Markdown (like Lab 10's System Integrity Report).
# Usage: bash scripts/sovereign-check.sh [report file]   (ZTNA, Keycloak, halcyon-02 and the inspector up)
set -uo pipefail

REPORT="${1:-docs/reports/sovereign.md}"
TELLER="http://teller.halcyon.local"
SCORE='{"records": [{"age": 45, "years_customer": 12, "avg_balance_k": 30.5, "monthly_transfers": 20, "overdrafts_12m": 3, "country_risk": 0.4, "products": 2}]}'
rows=()
fail=0

check() {  # check <area> <description> <command...>
  local area="$1" what="$2"; shift 2
  if "$@" >/dev/null 2>&1; then
    printf '  [ok]   %-12s %s\n' "$area" "$what"; rows+=("| $area | $what | ok |")
  else
    printf '  [FAIL] %-12s %s\n' "$area" "$what"; rows+=("| $area | $what | **FAIL** |"); fail=1
  fi
}

status_of() {  # status_of <extra curl arguments...>: the HTTP status of a risk-score request
  curl -s -o /dev/null -w '%{http_code}' --max-time 30 "$TELLER/v1/risk/score" -H 'Content-Type: application/json' -d "$SCORE" "$@"
}

enclave_attests()   { uv run python -m attest.enclave attest; }
gpu_attests()       { uv run python -m attest.gpu_verify; }
node_attests()      { just measure-boot && uv run python -m attest.verifier attest && uv run python -m attest.gate; }
weights_sealed()    {  # the cluster holds only ciphertext: no array names from the .npz zip
  [ "$(kubectl -n teller get configmap teller-risk-model -o jsonpath='{.binaryData.risk\.npz\.enc}' | base64 -d | grep -c w0.npy)" = 0 ]
}
registry_only()     {  # every Halcyon image in teller comes from the bank's registry
  ! kubectl get pods -n teller -o jsonpath='{..image}' | tr ' ' '\n' | grep halcyon/ | grep -v '^registry.halcyon.local:5000/'
}
south_ready()       { kubectl get node halcyon-02 --no-headers | grep -w Ready; }
forged_refused()    { [ "$(status_of -H 'X-Halcyon-User: omar.credit')" != 200 ]; }
staff_admitted()    { [ "$(status_of -H "Authorization: Bearer $(just token omar.credit)")" = 200 ]; }
device_refused()    { [ "$(status_of -H "Authorization: Bearer $(just token visitor.byod)")" = 403 ]; }
keys_in_hsm()       {
  ! ls ~/.halcyon/keys/*-2026.pem 2>/dev/null | grep -v -e device-2026 -e verifier-2026 &&
    [ "$(uv run python -m attest.hsm list | grep -c 'extractable=False')" -ge 8 ]
}
vault_unsealed()    { BAO_ADDR=http://127.0.0.1:8200 bao status -format=json | jq -e '.sealed == false and .type == "pkcs11"'; }
drill_on_record()   { test -s compliance/drills/failover-lab-88.md; }
inspector_blocks()  { just fetch "https://search.redteam.svc.cluster.local/search?q=HSK-7Q2F9C41" | grep '^403'; }

echo "Halcyon sovereign deployment check"

check "Enclave"   "simulated TEE attests, approved code"          enclave_attests
check "GPU"       "simulated confidential GPU meets policy"       gpu_attests
check "Node"      "measured boot attests, gate open"              node_attests
check "Weights"   "risk model stored as ciphertext only"          weights_sealed
check "Registry"  "Teller's images come from the bank registry"   registry_only
check "Cluster"   "standby node halcyon-02 Ready"                 south_ready
check "ZTNA"      "forged identity header refused"                forged_refused
check "ZTNA"      "signed-in staff admitted"                      staff_admitted
check "ZTNA"      "unmanaged device refused"                      device_refused
check "HSM"       "bank keys inside the HSM, none exportable"     keys_in_hsm
check "Vault"     "OpenBao unsealed by the HSM"                   vault_unsealed
check "Failover"  "region drill on record"                        drill_on_record
check "Egress"    "inspector blocks a secret leaving"             inspector_blocks

mkdir -p "$(dirname "$REPORT")"
{
  echo "# Halcyon Sovereign Deployment Report"
  echo
  echo "- Date (UTC): $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "- Project checkpoint: $(git describe --tags --always 2>/dev/null)"
  echo "- Nodes: $(kubectl get nodes -L topology.kubernetes.io/region --no-headers | awk '{print $1 " (" $NF ", " $2 ")"}' | paste -sd ' ')"
  echo "- Gateway image: $(kubectl -n teller get deploy teller-gateway -o jsonpath='{.spec.template.spec.containers[0].image}')"
  echo "- Simulated parts: enclave (Lab 81), GPU evidence (Lab 82), TPM (swtpm, Lab 83), HSM (SoftHSM2, Lab 87)"
  echo
  echo "| Area | Check | Result |"
  echo "|---|---|---|"
  printf '%s\n' "${rows[@]}"
  echo
  if [ "$fail" -eq 0 ]; then echo "**Result: all checks passed.**"; else echo "**Result: some checks failed.**"; fi
} > "$REPORT"

echo "Report written to $REPORT"
if [ "$fail" -eq 0 ]; then echo "Sovereign deployment verified."; else echo "Sovereign deployment needs attention."; fi
exit "$fail"
