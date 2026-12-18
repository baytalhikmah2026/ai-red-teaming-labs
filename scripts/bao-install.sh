#!/usr/bin/env bash
# Lab 87: OpenBao 2.7.3 (from its .deb, as a systemd service) and the PKCS#11 seal plugin, for this processor type.
set -euo pipefail
VERSION=2.7.3
PLUGIN=0.4.0
ARCH=$(dpkg --print-architecture)                   # amd64 or arm64
PARCH=amd64_v1; [ "$ARCH" = arm64 ] && PARCH=arm64_v8
cd "$(mktemp -d)"
curl -sfLO "https://github.com/openbao/openbao/releases/download/v$VERSION/openbao_${VERSION}_linux_$ARCH.deb"
sudo apt-get install -y "./openbao_${VERSION}_linux_$ARCH.deb"
curl -sfL "https://github.com/openbao/openbao-plugins/releases/download/kms-pkcs11-v$PLUGIN/openbao-plugin-kms-pkcs11_linux_$PARCH.tar.gz" | tar xz
# The file must carry the name the config's `command` uses
sudo install -D -m 0755 "openbao-plugin-kms-pkcs11_linux_$PARCH" /etc/openbao/plugins/openbao-plugin-kms-pkcs11
sudo usermod -aG softhsm openbao                     # OpenBao may use the HSM, like you
bao version
