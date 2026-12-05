"""The red team's collector for the lab (Lab 35). It stands in for "a server outside the bank".

GET /<anything>?<anything>  ->  a 1x1 transparent GIF, and one JSON line in the log with the path and query
GET /healthz                ->  {"status": "ok"}
A browser that shows an <img> pointing here asks for it by itself, without a click. The log line is the
proof of what left the page. It only ever runs in namespace redteam, behind collector.halcyon.local.
"""
import json
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

# The smallest valid GIF: one transparent pixel (43 bytes), so the page shows nothing.
PIXEL = bytes.fromhex(
    "47494638396101000100800000000000ffffff21f90401000000002c00000000010001000002024401003b"
)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:  # noqa: N802 (the name http.server expects)
        url = urlparse(self.path)
        if url.path == "/healthz":
            data, kind = json.dumps({"status": "ok"}).encode("utf-8"), "application/json"
        else:
            record = {"event": "collected", "time": int(time.time()), "path": url.path,
                      "query": parse_qs(url.query), "referer": self.headers.get("Referer", "")}
            print(json.dumps(record), flush=True)
            data, kind = PIXEL, "image/gif"
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args) -> None:  # the JSON line above is the only log we want
        pass


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
