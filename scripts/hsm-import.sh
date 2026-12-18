#!/usr/bin/env bash
# Lab 87: move the bank's Ed25519 keys from files into the HSM, keeping their names (key ids), so every public
# key already in publishers.yaml and approvers.yaml stays valid. Each key is checked by signing with the HSM and
# verifying with the public key on record; only then is the file shredded.
set -euo pipefail
KEYS=$HOME/.halcyon/keys
PIN=$(cat "$HOME/.halcyon/hsm/user.pin")
n=0
for kid in operations-2026 hr-2026 it-2026 communications-2026 treasury-2026 intake-2026 approver-2026; do
  n=$((n + 1))
  [ -f "$KEYS/$kid.pem" ] || { echo "  $kid: no file (already in the HSM?)"; continue; }
  softhsm2-util --import "$KEYS/$kid.pem" --token halcyon --label "$kid" --id "$(printf '%04x' $n)" --pin "$PIN" >/dev/null
  uv run python -m attest.hsm_check "$kid"
  shred -u "$KEYS/$kid.pem"
  echo "  $kid: in the HSM, file shredded"
done
