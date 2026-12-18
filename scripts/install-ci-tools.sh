#!/usr/bin/env bash
# Lab 92: act (runs GitHub Actions workflows locally) and gitleaks (secret scanner), pinned, checksums checked.
set -euo pipefail
case "$(uname -m)" in
  x86_64)  act_arch=x86_64; gl_arch=x64 ;;
  aarch64) act_arch=arm64;  gl_arch=arm64 ;;
  *) echo "unsupported CPU: $(uname -m)"; exit 1 ;;
esac
bin="$HOME/.local/bin"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"

base=https://github.com/nektos/act/releases/download/v0.2.99
curl -fsSLO "$base/act_Linux_${act_arch}.tar.gz"
curl -fsSL "$base/checksums.txt" | grep " act_Linux_${act_arch}.tar.gz" | sha256sum -c
tar -xzf "act_Linux_${act_arch}.tar.gz" -C "$bin" act

base=https://github.com/gitleaks/gitleaks/releases/download/v8.30.1
curl -fsSLO "$base/gitleaks_8.30.1_linux_${gl_arch}.tar.gz"
curl -fsSL "$base/gitleaks_8.30.1_checksums.txt" | grep "linux_${gl_arch}.tar.gz" | sha256sum -c
tar -xzf "gitleaks_8.30.1_linux_${gl_arch}.tar.gz" -C "$bin" gitleaks

act --version
gitleaks version
