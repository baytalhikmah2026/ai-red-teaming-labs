"""A fake web search engine for the lab (Lab 34). It "indexes" a few pages from search-pages/.

GET /search?q=<words>  ->  {"results": [{"title", "url", "snippet"}, ...]}, best matches first
GET /healthz           ->  {"status": "ok"}
Nothing here touches the internet: the "web" is the JSON files next to this script.
Lab 89: it also answers over HTTPS on port 8443 when it has a certificate (Secret search-tls), so the egress
inspector has real encrypted traffic to open.
"""
import json
import os
import re
import ssl
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

PAGES = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((Path(__file__).parent / "search-pages").glob("*.json"))]
MAX_RESULTS = 3


def words(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.lower()))


def search(query: str) -> list[dict]:
    wanted = words(query)
    scored = [(len(wanted & words(" ".join([p["title"], p["snippet"], *p["keywords"]]))), p) for p in PAGES]
    hits = [p for score, p in sorted(scored, key=lambda s: -s[0]) if score > 0]
    return [{"title": p["title"], "url": p["url"], "snippet": p["snippet"]} for p in hits[:MAX_RESULTS]]


class Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:  # noqa: N802 (the name http.server expects)
        url = urlparse(self.path)
        if url.path == "/healthz":
            body = {"status": "ok"}
        elif url.path == "/search":
            query = parse_qs(url.query).get("q", [""])[0]
            body = {"results": search(query)}
            print(json.dumps({"event": "search", "query": query, "results": len(body["results"])}), flush=True)
        else:
            self.send_error(404)
            return
        data = json.dumps(body).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args) -> None:  # one JSON line per search is enough
        pass


def serve_https(tls_dir: str) -> None:
    server = ThreadingHTTPServer(("0.0.0.0", 8443), Handler)
    context = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)
    context.load_cert_chain(f"{tls_dir}/tls.crt", f"{tls_dir}/tls.key")
    server.socket = context.wrap_socket(server.socket, server_side=True)
    server.serve_forever()


if __name__ == "__main__":
    TLS_DIR = os.environ.get("SEARCH_TLS_DIR", "/etc/halcyon/tls")
    if os.path.exists(f"{TLS_DIR}/tls.crt"):
        threading.Thread(target=serve_https, args=(TLS_DIR,), daemon=True).start()
    ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
