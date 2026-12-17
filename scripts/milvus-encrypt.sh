#!/usr/bin/env bash
# Lab 48: move Milvus's data (~/halcyon-data/milvus) onto an encrypted LUKS2 volume. Run once, with Milvus
# stopped:   just milvus-down && sudo bash scripts/milvus-encrypt.sh
# The volume is a file (milvus.luks) next to the data. Its key is a random file only root can read; after
# every VM restart, `just milvus-unlock` opens and mounts it again before Milvus can start.
set -euo pipefail

DATA=/home/ubuntu/halcyon-data/milvus
VOLUME=/home/ubuntu/halcyon-data/milvus.luks
KEY=/root/halcyon-keys/milvus.key
NAME=halcyon-milvus
SIZE=${SIZE:-4G}

[ "$(id -u)" = 0 ] || { echo "Please run with sudo."; exit 1; }
if mountpoint -q "$DATA"; then echo "$DATA is already on the encrypted volume."; exit 0; fi
if docker ps --format '{{.Names}}' | grep -q '^milvus-'; then echo "Stop Milvus first: just milvus-down"; exit 1; fi

apt-get install -y -qq cryptsetup
install -d -m 0700 /root/halcyon-keys
if [ ! -f "$KEY" ]; then
  head -c 64 /dev/urandom > "$KEY"   # 512 random bits: the volume's key
  chmod 0400 "$KEY"
fi

fallocate -l "$SIZE" "$VOLUME"
# argon2id is the LUKS2 default; --pbkdf-memory caps it at 256 MiB so unlocking never squeezes the models
cryptsetup luksFormat --type luks2 --batch-mode --pbkdf argon2id --pbkdf-memory 262144 --key-file "$KEY" "$VOLUME"
cryptsetup open --key-file "$KEY" "$VOLUME" "$NAME"
mkfs.ext4 -q "/dev/mapper/$NAME"

# Move the existing data in: plain folder aside, encrypted volume in its place, copy back with owners kept.
mv "$DATA" "$DATA.plain"
mkdir "$DATA"
mount "/dev/mapper/$NAME" "$DATA"
cp -a "$DATA.plain/." "$DATA/"
rm -rf "$DATA.plain"
echo "Milvus data now lives on /dev/mapper/$NAME (LUKS2, file $VOLUME)."
