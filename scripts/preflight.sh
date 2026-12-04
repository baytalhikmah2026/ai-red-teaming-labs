#!/usr/bin/env bash
# Pre-flight check for the Halcyon sandbox VM (halcyon-01).
# Prints one line per check and exits 1 if any check fails.
set -uo pipefail

fail=0
ok()   { printf '  [ok]   %s\n' "$1"; }
bad()  { printf '  [FAIL] %s\n' "$1"; fail=1; }

echo "Halcyon pre-flight on $(hostname)"

. /etc/os-release
if [ "${VERSION_ID}" = "24.04" ]; then ok "Ubuntu ${VERSION_ID}"; else bad "Ubuntu 24.04 expected, found ${VERSION_ID}"; fi

cpus=$(nproc)
if [ "${cpus}" -ge 4 ]; then ok "${cpus} CPUs"; else bad "4 CPUs expected, found ${cpus}"; fi

mem_mib=$(awk '/MemTotal/ {print int($2/1024)}' /proc/meminfo)
if [ "${mem_mib}" -ge 9500 ]; then ok "${mem_mib} MiB memory"; else bad "about 10 GiB memory expected, found ${mem_mib} MiB"; fi

disk_gb=$(df -BG --output=size / | tail -1 | tr -dc '0-9')
if [ "${disk_gb}" -ge 55 ]; then ok "${disk_gb} GB disk"; else bad "60 GB disk expected, found ${disk_gb} GB"; fi

ci=$(cloud-init status 2>/dev/null | awk '{print $2}')
if [ "${ci}" = "done" ]; then ok "cloud-init done"; else bad "cloud-init status: ${ci:-unknown}"; fi

if curl -fsS --max-time 10 -o /dev/null https://github.com; then ok "outbound HTTPS"; else bad "no outbound HTTPS (needed for installs)"; fi

if command -v k3s >/dev/null 2>&1; then
  node=$(kubectl get node halcyon-01 --no-headers 2>/dev/null | awk '{print $2}')
  if [ "${node}" = "Ready" ]; then ok "Kubernetes node halcyon-01 Ready"; else bad "Kubernetes node halcyon-01: ${node:-not reachable}"; fi
fi

if [ "${fail}" -eq 0 ]; then echo "All checks passed."; else echo "Some checks failed."; fi
exit "${fail}"
