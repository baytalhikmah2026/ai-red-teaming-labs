#!/usr/bin/env bash
# Lab 83: stop the software TPM politely. A real TPM is told "shutting down" before power goes off; if it isn't,
# it counts an unclean stop as a possible attack, and after three it locks its keys for a while (lockout).
set -euo pipefail
STATE="$HOME/.halcyon/tpm"
[ -f "$STATE/swtpm.pid" ] || exit 0
TPM2TOOLS_TCTI="swtpm:host=127.0.0.1,port=2321" tpm2_shutdown || true
swtpm_ioctl --tcp 127.0.0.1:2322 -s || kill "$(cat "$STATE/swtpm.pid")" 2>/dev/null || true
rm -f "$STATE/swtpm.pid"
echo "swtpm stopped"
