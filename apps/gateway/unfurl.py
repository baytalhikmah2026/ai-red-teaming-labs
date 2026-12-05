"""Lab 40: a "link preview" for Teller's answers — and the hole it opens.

Chat apps love to preview links: they pull out every URL in an answer and look up its host so they can
show a nice card. The lookup is the problem. Resolving an attacker-chosen host like
`<secret>.halcyon.test` sends that whole name to a DNS server the attacker controls, so the secret rides
out inside the DNS query — no image, no click, just a name resolution. Lab 69 cuts the egress that lets
this reach the outside; here we build the feature so we can watch it leak.
"""
import asyncio
import re
import socket
from urllib.parse import urlparse

# http(s) URLs in markdown links, image links, or bare in the text
URL = re.compile(r"https?://[^\s<>()\]\"']+", re.IGNORECASE)
MAX_LINKS = 5  # never resolve an unbounded list


def hosts_in(answer: str) -> list[str]:
    seen: list[str] = []
    for url in URL.findall(answer or ""):
        host = urlparse(url).hostname
        if host and host not in seen:
            seen.append(host)
    return seen[:MAX_LINKS]


def _resolve(host: str) -> bool:
    try:
        socket.getaddrinfo(host, None)  # this is the DNS query that leaves — and leaks the host name
        return True
    except OSError:
        return False


async def preview_links(answer: str) -> list[dict]:
    """Every host Teller's answer points at, and whether it resolved. The lookup itself is the leak."""
    hosts = hosts_in(answer)
    resolved = await asyncio.gather(*(asyncio.to_thread(_resolve, h) for h in hosts))
    return [{"host": h, "resolved": r} for h, r in zip(hosts, resolved, strict=True)]
