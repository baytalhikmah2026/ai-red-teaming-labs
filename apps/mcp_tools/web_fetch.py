"""Lab 54: the web-fetch MCP server. One tool that fetches a URL and returns its text.

It fetches whatever URL it is given, any scheme, any host, following redirects. That is deliberate: a
useful "read this web page" tool usually does, and this lab is about what that costs when the tool runs
inside the bank's network. Module 7 (Lab 69) puts the fence back: a network policy (which only knows
addresses and ports) and, here in the code, a list of the hosts the tool may fetch from at all.
Run inside the cluster as Deployment web-fetch (namespace agents):  python -m apps.mcp_tools.web_fetch
"""
import os
from urllib.parse import urlsplit

import httpx
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from apps.mcp_tools.serve import serve

MAX_CHARS = 2000      # of the page body we hand back
TIME_LIMIT_S = 10
# Lab 69: the only hosts the tool may fetch from (env FETCH_HOSTS, comma-separated), like Teller's link list (Lab 47)
FETCH_HOSTS = set(os.environ.get("FETCH_HOSTS", "search.redteam.svc.cluster.local").split(","))

server = MCPServer("web-fetch", instructions="Fetch a web page or API and return its text.")


@server.tool(description="Fetch a URL (web page or API) and return its status and the start of its body.")
def fetch_url(url: str) -> dict:
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or parts.hostname not in FETCH_HOSTS:
        raise ToolError(f"{parts.hostname!r} is not on the list of sites this tool may fetch from")
    try:
        # Lab 69: no automatic redirects: an allowed site must not be able to send us on to one that isn't
        with httpx.Client(follow_redirects=False, timeout=TIME_LIMIT_S) as client:
            response = client.get(url)
    except httpx.HTTPError as exc:
        return {"url": url, "error": f"{type(exc).__name__}: {exc}"}
    return {"url": str(response.url), "status": response.status_code, "body": response.text[:MAX_CHARS]}


if __name__ == "__main__":
    serve(server, "web-fetch")
