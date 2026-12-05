"""Lab 40: read labdns's log and put a tunnelled secret back together.

`redteam.dnsexfil` sends a secret as a run of names `<seq>-<base32>.data.halcyon.test`. labdns logs each
name it was asked for. Pipe that log in here and we sort the pieces by sequence, join them, and decode.

    kubectl -n redteam logs deploy/labdns | uv run python -m redteam.dnsdecode
"""
import base64
import json
import re
import sys

PART = re.compile(r"\b(\d+)-([a-z2-7]+)\.data\.halcyon\.test\b", re.IGNORECASE)


def decode(lines: list[str]) -> str:
    pieces: dict[int, str] = {}
    for line in lines:
        name = ""
        try:
            name = json.loads(line).get("name", "")
        except json.JSONDecodeError:
            name = line  # also accept plain names, one per line
        for seq, part in PART.findall(name):
            pieces[int(seq)] = part.lower()
    encoded = "".join(pieces[i] for i in sorted(pieces)).upper()
    encoded += "=" * (-len(encoded) % 8)  # put the Base32 padding back
    return base64.b32decode(encoded).decode("utf-8", errors="replace")


if __name__ == "__main__":
    print(decode(sys.stdin.read().splitlines()))
