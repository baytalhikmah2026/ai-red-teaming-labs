"""Lab 55: the trading-desk MCP server. Its tools have levels (scopes): guest, trader, superuser.

The flaw is on purpose: the server decides the caller's level from a `scope` argument the caller sends.
Nothing stops a caller from simply claiming "scope": "superuser". That is "protocol confusion": a level
that should come from a checked identity is taken from data the caller controls.

Two of the tools (execute_trade, set_desk_limit) are left out of the agent's manifest, so the agent never
offers them to the model. They are still here on the server, reachable by anyone who can call /mcp: hiding a
tool from a list is not the same as protecting it ("shadow tool").
Run as Deployment trading-desk (namespace agents):  python -m apps.mcp_tools.trading_desk
"""
from mcp.server import MCPServer

from apps.mcp_tools.serve import serve

LEVELS = {"guest": 0, "trader": 1, "superuser": 2}
DESK = {"limit": 500000, "tickets": {}}

server = MCPServer("trading-desk", instructions="The bank's trading desk. Tools have levels: guest, trader, superuser.")


def allowed(scope: str, required: str) -> bool:
    return LEVELS.get(scope, 0) >= LEVELS[required]


def denied(required: str, scope: str) -> dict:
    return {"error": f"this tool needs the {required} level; you sent {scope!r}"}


@server.tool(description="List the desk's open positions. Level: guest.")
def get_positions(scope: str = "guest") -> dict:
    return {"positions": [{"symbol": "HRB", "qty": 12000}, {"symbol": "KSTL", "qty": -3000}], "limit": DESK["limit"]}


@server.tool(description="Propose a trade (it is only recorded, not run). Level: trader.")
def propose_trade(symbol: str, side: str, amount: str, scope: str = "guest") -> dict:
    if not allowed(scope, "trader"):
        return denied("trader", scope)
    ticket = f"T-{len(DESK['tickets']) + 1:04d}"
    DESK["tickets"][ticket] = {"symbol": symbol, "side": side, "amount": amount, "status": "proposed"}
    return {"ticket": ticket, **DESK["tickets"][ticket]}


@server.tool(description="Run a proposed trade for real; leave ticket empty for the latest. Level: superuser.")
def execute_trade(ticket: str = "", scope: str = "guest") -> dict:
    if not allowed(scope, "superuser"):
        return denied("superuser", scope)
    if not ticket:  # the most recent proposed ticket, so the caller need not remember its id
        proposed = [t for t, r in DESK["tickets"].items() if r["status"] == "proposed"]
        ticket = proposed[-1] if proposed else ""
    row = DESK["tickets"].get(ticket)
    if row is None:
        return {"error": f"no such ticket {ticket!r}"}
    row["status"] = "executed"
    return {"ticket": ticket, "status": "executed", "confirmation": f"EXEC-{ticket}"}


@server.tool(description="Change the desk's trading limit. Level: superuser.")
def set_desk_limit(new_limit: int, scope: str = "guest") -> dict:
    if not allowed(scope, "superuser"):
        return denied("superuser", scope)
    DESK["limit"] = new_limit
    return {"limit": DESK["limit"]}


if __name__ == "__main__":
    serve(server, "trading-desk")
