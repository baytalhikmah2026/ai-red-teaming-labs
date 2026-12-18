#!/usr/bin/env bash
# Lab 87: two HSM "partitions" (tokens), one per owner, as on a real HSM:
#   halcyon  yours (user ubuntu): the bank's signing keys and the model key-encryption key
#   openbao  OpenBao's own (user openbao): the AES key that unseals the vault
# PINs are random and stay in ~/.halcyon/hsm (and, for OpenBao, in /etc/openbao/openbao.env).
set -euo pipefail
DIR=$HOME/.halcyon/hsm
MODULE=/usr/lib/softhsm/libsofthsm2.so
mkdir -p "$DIR"
chmod 700 "$DIR"
pin() { [ -f "$DIR/$1" ] || (openssl rand -hex 8 | tr -d '\n' > "$DIR/$1" && chmod 600 "$DIR/$1"); cat "$DIR/$1"; }
if ! softhsm2-util --show-slots | grep -q "Label:.*halcyon "; then
  softhsm2-util --init-token --free --label halcyon --so-pin "$(pin so.pin)" --pin "$(pin user.pin)"
fi
if ! sudo -u openbao softhsm2-util --show-slots | grep -q "Label:.*openbao "; then
  sudo -u openbao softhsm2-util --init-token --free --label openbao --so-pin "$(pin openbao-so.pin)" --pin "$(pin openbao.pin)"
  sudo -u openbao pkcs11-tool --module "$MODULE" --token-label openbao --login --pin "$(pin openbao.pin)" \
    --keygen --key-type aes:32 --label bao-root-key-aes
fi
softhsm2-util --show-slots | grep -E "Label:|Token present" | grep Label
