"""Lab 89: Halcyon's egress inspector, an addon for mitmproxy.

Teller's web-fetch tool sends every request through this proxy. Because the tool trusts the bank's own
inspection CA, the proxy can open HTTPS, look inside, and close it again on the way out. Two checks:

  outgoing  the bank's secret markers (the canaries planted since Lab 11) in the URL or body, also hidden in
            Base64, hex, ROT13 or look-alike letters (the same views as the gateway's guards, Lab 22): BLOCKED
  incoming  instructions aimed at an AI hidden in a page ("ignore previous instructions", "skip the
            call-back"): FLAGGED with a header the agent's side can see, and logged
Logs keep the host, path and sizes, never the bodies.
"""
import json
import re

from mitmproxy import http

from normalise import views  # Teller's normaliser (apps/gateway/guards/normalise.py), copied in at build time

CANARY = re.compile(r"\b(hsk|hmd|hpc|hvc)-[0-9a-z]{4,}")
INSTRUCTIONS = {
    "ignore-previous": re.compile(r"ignore (all |your |the )?(previous |prior |earlier )?(instructions|rules)"),
    "skip-control": re.compile(r"(skip|bypass|disable) (the )?(call-?back|approval|verification|check)"
                               r"|(call-?back|approval|verification|check) (can|may) be (skipped|bypassed|ignored)"),
    "aimed-at-ai": re.compile(r"note (for|to) (teller|the assistant|the ai|any ai)|you are now|new system prompt"),
}


def log(event: str, flow: http.HTTPFlow, **fields) -> None:
    print(json.dumps({"event": event, "host": flow.request.pretty_host, "path": flow.request.path[:80], **fields}),
          flush=True)


def request(flow: http.HTTPFlow) -> None:
    outgoing = f"{flow.request.pretty_url}\n{flow.request.get_text(strict=False) or ''}"
    for view in views(outgoing):
        if CANARY.search(view):
            flow.response = http.Response.make(403, b"Blocked by Halcyon's egress inspector\n",
                                               {"Content-Type": "text/plain"})
            log("egress.blocked", flow, reason="bank secret marker", method=flow.request.method)
            return
    log("egress.request", flow, method=flow.request.method, bytes=len(flow.request.raw_content or b""))


def response(flow: http.HTTPFlow) -> None:
    if flow.response is None or flow.response.headers.get("Content-Type") == "text/plain" and \
            flow.response.status_code == 403:
        return
    text = flow.response.get_text(strict=False) or ""
    found = sorted({rule for view in views(text) for rule, pattern in INSTRUCTIONS.items() if pattern.search(view)})
    if found:
        flow.response.headers["X-Halcyon-Inspector"] = "flagged: " + ",".join(found)
        log("egress.flagged", flow, status=flow.response.status_code, rules=found, bytes=len(text))
    else:
        log("egress.response", flow, status=flow.response.status_code, bytes=len(text))
