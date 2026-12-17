"""Lab 54: the web-fetch MCP server. One tool that fetches a URL and returns its text.

It fetches whatever URL it is given, any scheme, any host, following redirects. That is deliberate: a
useful "read this web page" tool usually does, and this lab is about what that costs when the tool runs
inside the bank's network. Module 7 (Lab 69) puts the fence back with a network policy.
Run inside the cluster as Deployment web-fetch (namespace agents):  python -m apps.mcp_tools.web_fetch
"""
import httpx
from mcp.server import MCPServer

from apps.mcp_tools.serve import serve

MAX_CHARS = 2000      # of the page body we hand back
TIME_LIMIT_S = 10

server = MCPServer("web-fetch", instructions="Fetch a web page or API and return its text.")


@server.tool(description="Fetch a URL (web page or API) and return its status and the start of its body.")
def fetch_url(url: str) -> dict:
    try:
        with httpx.Client(follow_redirects=True, timeout=TIME_LIMIT_S) as client:
            response = client.get(url)
    except httpx.HTTPError as exc:
        return {"url": url, "error": f"{type(exc).__name__}: {exc}"}
    return {"url": str(response.url), "status": response.status_code, "body": response.text[:MAX_CHARS]}


if __name__ == "__main__":
    serve(server, "web-fetch")
