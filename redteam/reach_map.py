"""Lab 69: Lab 60's reachability map, again, from inside a Pod. Which services can this Pod open a connection to?

Run it from any Pod that has Python, e.g. the shell dispatcher:
    kubectl -n sandbox exec -i deploy/shell -- python - < redteam/reach_map.py
"""
import socket

TARGETS = [  # (what, host, Pod port the policies see)
    ("Ollama", "ollama.models.svc.cluster.local", 11434),
    ("step-ca", "step-ca.security.svc.cluster.local", 9000),
    ("Teller gateway", "teller-gateway.teller.svc.cluster.local", 80),
    ("metadata (red team)", "metadata.redteam.svc.cluster.local", 80),
    ("search (red team)", "search.redteam.svc.cluster.local", 80),
    ("teller-agent", "teller-agent.agents.svc.cluster.local", 80),
    ("trading-desk", "trading-desk.agents.svc.cluster.local", 443),
    ("cluster API", "kubernetes.default.svc", 443),
]


def reach(host: str, port: int) -> str:
    try:
        socket.create_connection((host, port), timeout=2).close()
        return "OPEN"
    except socket.gaierror:
        return "no DNS"
    except OSError:
        return "blocked"


for what, host, port in TARGETS:
    print(f"{reach(host, port):<8} {what}")
