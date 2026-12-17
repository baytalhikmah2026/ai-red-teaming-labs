"""Lab 43: the parser's whole job inside its sandbox. Read one file, print its text as one JSON line, exit.

It runs in a throw-away Pod in namespace sandbox: no network, no service-account token, a read-only
filesystem, small CPU and memory limits and a time limit. The file arrives read-only in /input; the
result leaves only through the Pod's log. If a booby-trapped document ever makes the parser misbehave,
it finds itself in an empty room with nothing to read, nowhere to write and nobody to call.

Before parsing it looks for a way out (DNS, then a connection to Teller's gateway) and reports what it
found, so you can see the room is sealed.
"""
import json
import os
import socket
from pathlib import Path

from rag.parse import parse

INPUT = Path("/input/document")
PROBE_HOST = os.environ.get("PROBE_HOST", "teller-gateway.teller.svc.cluster.local")
PROBE_PORT = 80
MAX_TEXT = 200_000  # characters; a document bigger than this is cut, never streamed without end


def network_probe() -> str:
    try:
        address = socket.getaddrinfo(PROBE_HOST, PROBE_PORT, type=socket.SOCK_STREAM)[0][4]
    except OSError:
        return "blocked (no DNS)"
    try:
        socket.create_connection(address[:2], timeout=3).close()
    except OSError:
        return "blocked (no connection)"
    return f"OPEN (reached {PROBE_HOST})"


def main() -> None:
    name = os.environ.get("DOC_NAME", "document")
    data = INPUT.read_bytes()
    suffix = Path(name).suffix
    # parse() decides by the file name's ending, so give it a copy with the right one in a private tmp folder
    work = Path("/tmp") / f"input{suffix}"
    work.write_bytes(data)
    parsed = parse(work)
    print(json.dumps({"doc_name": name, "title": parsed.title[:256], "text": parsed.text[:MAX_TEXT],
                      "bytes": len(data), "network": network_probe()}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
