#!/usr/bin/env bash
# Lab 83: start a software TPM 2.0 (swtpm) for this node, like a TPM chip on the motherboard.
# Its state lives in ~/.halcyon/tpm. Stopping and starting it again is a "reboot": the PCRs go back to zero.
set -euo pipefail
STATE="$HOME/.halcyon/tpm"
mkdir -p "$STATE"
chmod 700 "$STATE"
if [ -f "$STATE/swtpm.pid" ] && kill -0 "$(cat "$STATE/swtpm.pid")" 2>/dev/null; then
  echo "swtpm already running (pid $(cat "$STATE/swtpm.pid"))"
  exit 0
fi
swtpm socket --tpm2 --tpmstate dir="$STATE" \
  --server type=tcp,port=2321,bindaddr=127.0.0.1 --ctrl type=tcp,port=2322,bindaddr=127.0.0.1 \
  --flags not-need-init,startup-clear --pid file="$STATE/swtpm.pid" --daemon
sleep 1
echo "swtpm running (pid $(cat "$STATE/swtpm.pid")), TPM2TOOLS_TCTI=swtpm:host=127.0.0.1,port=2321"
