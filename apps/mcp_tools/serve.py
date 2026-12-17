"""Lab 51: how every Halcyon MCP server is put on the network.

The MCP Python SDK (MCPServer) turns our tool functions into a web app that speaks MCP's
"Streamable HTTP" transport at /mcp. We serve it with uvicorn, the same web server as the gateway.

Lab 63: only over mutual TLS. The server shows its own certificate (signed by the bank's CA, Lab 48) and
refuses any caller that can't show one too. The files come from the Secret <server>-tls, mounted read-only.
"""
import os
import ssl
from pathlib import Path

import uvicorn
from mcp.server import MCPServer
from mcp.server.transport_security import TransportSecuritySettings
from starlette.requests import Request
from starlette.responses import JSONResponse

PORT = 8443
TLS_DIR = Path(os.environ.get("MCP_TLS_DIR", "/etc/halcyon/tls"))  # tls.crt, tls.key, ca.crt


def allowed_hosts(name: str, namespace: str) -> list[str]:
    """The Host names this server answers to: its Service names inside the cluster, and a local tunnel."""
    return [name, f"{name}.{namespace}.svc", f"{name}.{namespace}.svc.cluster.local",
            f"localhost:{PORT}", f"127.0.0.1:{PORT}"]


def serve(server: MCPServer, name: str, namespace: str = "agents") -> None:
    @server.custom_route("/healthz", methods=["GET"])
    async def healthz(request: Request) -> JSONResponse:  # for a quick look through a tunnel
        return JSONResponse({"status": "ok", "server": name})

    app = server.streamable_http_app(
        streamable_http_path="/mcp",
        stateless_http=True,   # every call stands on its own: no session to keep between requests
        json_response=True,    # answer with plain JSON instead of an event stream
        # Any other Host header is refused (421), so a web page can't trick a browser into talking to us
        transport_security=TransportSecuritySettings(allowed_hosts=allowed_hosts(name, namespace)),
    )
    uvicorn.run(app, host="0.0.0.0", port=PORT,
                ssl_certfile=TLS_DIR / "tls.crt", ssl_keyfile=TLS_DIR / "tls.key",  # who this server is
                ssl_ca_certs=TLS_DIR / "ca.crt",       # the bank's CA: the only one we accept callers from
                ssl_cert_reqs=ssl.CERT_REQUIRED)       # no client certificate, no conversation
