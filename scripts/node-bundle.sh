#!/usr/bin/env bash
# Lab 85: pack everything halcyon-02 needs to join the cluster WITHOUT the internet ("sneakernet"):
# the K3s binary and its images (downloaded here, on the connected side), the installer, the agent settings
# with the server address and join token, the registry settings and the bank's CA. Carried over with
# `multipass transfer` on your computer, the way a USB stick would cross into an air-gapped room.
set -euo pipefail
VERSION="v1.37.2+k3s1"
ARCH=$(dpkg --print-architecture)                  # amd64 or arm64
BIN=k3s; [ "$ARCH" = arm64 ] && BIN=k3s-arm64
URL="https://github.com/k3s-io/k3s/releases/download/${VERSION//+/%2B}"
OUT="$HOME/halcyon-bundle"
IP=$(hostname -I | awk '{print $1}')
mkdir -p "$OUT"
[ -f "$OUT/k3s" ] || curl -sfL -o "$OUT/k3s" "$URL/$BIN"
[ -f "$OUT/k3s-airgap-images.tar.zst" ] || curl -sfL -o "$OUT/k3s-airgap-images.tar.zst" "$URL/k3s-airgap-images-$ARCH.tar.zst"
[ -f "$OUT/install.sh" ] || curl -sfL -o "$OUT/install.sh" https://get.k3s.io
cp cluster/k3s-agent-config.yaml "$OUT/config.yaml"
cp cluster/registries.yaml "$OUT/registries.yaml"
cp "$HOME/.halcyon/pki/ca.crt" "$OUT/halcyon-ca.crt"
sudo cat /var/lib/rancher/k3s/server/node-token > "$OUT/node-token"
chmod 600 "$OUT/node-token"
cat > "$OUT/join.sh" <<JOIN
#!/usr/bin/env bash
# Run on halcyon-02: sudo bash ~/halcyon-bundle/join.sh
set -euo pipefail
cd "\$(dirname "\$0")"
grep -q registry.halcyon.local /etc/hosts || echo "$IP registry.halcyon.local" >> /etc/hosts
install -m 0755 k3s /usr/local/bin/k3s
install -D -m 0644 k3s-airgap-images.tar.zst /var/lib/rancher/k3s/agent/images/k3s-airgap-images.tar.zst
install -D -m 0644 config.yaml /etc/rancher/k3s/config.yaml
install -D -m 0644 registries.yaml /etc/rancher/k3s/registries.yaml
install -D -m 0644 halcyon-ca.crt /etc/rancher/k3s/halcyon-ca.crt
INSTALL_K3S_SKIP_DOWNLOAD=true INSTALL_K3S_VERSION="$VERSION" K3S_URL="https://$IP:6443" \
  K3S_TOKEN="\$(cat node-token)" sh install.sh agent
JOIN
chmod +x "$OUT/join.sh"
ls -lh "$OUT"
