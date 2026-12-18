"""Lab 83: measured boot for our node, the way firmware and the bootloader do it on real hardware.

Before each piece of the boot chain runs, its SHA-256 is "extended" into a PCR of the TPM:
    PCR_new = SHA-256(PCR_old || digest)
A PCR can only be extended, never set, so its final value is a fingerprint of everything in order. Every
extend is also written to an event log, so a verifier can replay the log and check it against the TPM.

The VM has no TPM and its firmware keeps no log we can read, so we measure the node's own chain ourselves:
the kernel and initrd into PCR 9 (what GRUB does), and the K3s pieces into PCR 14.

    uv run python -m attest.measure
"""
import hashlib
import json
import os
import subprocess
from pathlib import Path

from attest.enclave import OUT

TCTI = {"TPM2TOOLS_TCTI": "swtpm:host=127.0.0.1,port=2321"}
EVENTLOG = OUT / "eventlog.json"
BOOT_CHAIN = [  # (PCR, name, file), in boot order
    (9, "kernel", "/boot/vmlinuz"),
    (9, "initrd", "/boot/initrd.img"),
    (14, "k3s-binary", "/usr/local/bin/k3s"),
    (14, "k3s-config", "/etc/rancher/k3s/config.yaml"),
    (14, "containerd-template", "/var/lib/rancher/k3s/agent/etc/containerd/config-v3.toml.tmpl"),
]


def tpm(*args: str) -> str:
    return subprocess.run(list(args), env={**os.environ, **TCTI}, check=True,
                          capture_output=True, text=True).stdout


def sha256_of(path: str) -> str:
    """Kernel and K3s files belong to root, so read them through sudo (only their hash leaves)."""
    if os.access(path, os.R_OK):
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    return subprocess.run(["sudo", "sha256sum", path], check=True, capture_output=True,
                          text=True).stdout.split()[0]


def main() -> None:
    events = []
    for pcr, name, path in BOOT_CHAIN:
        digest = sha256_of(path)
        tpm("tpm2_pcrextend", f"{pcr}:sha256={digest}")
        events.append({"pcr": pcr, "name": name, "file": path, "sha256": digest})
        print(f"PCR {pcr:>2} <- {name:20} {digest[:16]}...")
    OUT.mkdir(exist_ok=True)
    EVENTLOG.write_text(json.dumps(events, indent=2))
    print(tpm("tpm2_pcrread", "sha256:9,14").rstrip())


if __name__ == "__main__":
    main()
