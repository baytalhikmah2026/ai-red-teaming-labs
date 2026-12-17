"""Lab 55: the trading-desk MCP server. Its tools have levels (scopes): guest, trader, superuser.

Lab 55 left a flaw on purpose: the level came from a `scope` argument the caller sent ("protocol confusion").
Lab 61 removes that argument. The level now arrives in the X-Halcyon-Scope header, set by the agent from its
manifest and the staff member's roles; the model never sees it and can't choose it. A header is still only
something the caller sends: Lab 63 (mTLS) and Lab 69 (network policy) make sure only the agent can send it,
and Lab 65 signs the most dangerous actions: execute_trade and set_desk_limit run only with a human's signed
approval in the X-Halcyon-Approval header, checked here as well as in the agent.

Lab 64: the arguments have real types (a number for amount, buy or sell for side), which MCP turns into the
tool's published schema and checks on every call; apps/mcp_tools/contracts/trading-desk.yaml says the same.

execute_trade and set_desk_limit check their level here, on the server, so hiding them from a list is no
longer their only protection. read_desk_file (Lab 61) shows path validation: it reads desk notes and nothing
outside their folder.
Run as Deployment trading-desk (namespace agents):  python -m apps.mcp_tools.trading_desk
"""
from pathlib import Path
from typing import Annotated, Literal

from mcp.server import MCPServer
from pydantic import Field
from mcp.server.mcpserver import Context
from mcp.server.mcpserver.exceptions import ToolError

from apps import approvals
from apps.mcp_tools.serve import serve

LEVELS = {"guest": 0, "trader": 1, "superuser": 2}
DESK = {"limit": 500000, "tickets": {}}
DESK_FILES = (Path(__file__).parent / "data" / "desk").resolve()  # the only folder read_desk_file may read
FILE_TYPES = {".md"}

server = MCPServer("trading-desk", instructions="The bank's trading desk. Tools have levels: guest, trader, superuser.")


def caller_scope(ctx: Context) -> str:
    """The level this call was granted, from the X-Halcyon-Scope header (guest if it is missing)."""
    scope = (ctx.headers or {}).get("x-halcyon-scope", "guest")
    return scope if scope in LEVELS else "guest"


def require_approval(ctx: Context, tool: str, **expected) -> None:
    """Lab 65: the desk checks the human's signed approval itself (it was already checked by the agent; a
    token works once per process, so the desk keeps its own list). It must be for this tool and these values."""
    try:
        claims = approvals.verify((ctx.headers or {}).get("x-halcyon-approval", ""), tool)
    except approvals.ApprovalError as exc:
        raise ToolError(f"approval refused: {exc}") from exc
    for key, value in expected.items():
        if claims.get("args", {}).get(key, value) != value:
            raise ToolError(f"approval refused: it was signed for {key}={claims['args'][key]!r}")


def require(ctx: Context, required: str) -> None:
    scope = caller_scope(ctx)
    if LEVELS[scope] < LEVELS[required]:
        # A ToolError becomes an MCP error result with this text, so the agent records the call as failed
        raise ToolError(f"this tool needs the {required} level; this call has {scope!r}")


@server.tool(description="List the desk's open positions. Level: guest.")
def get_positions(ctx: Context) -> dict:
    require(ctx, "guest")
    return {"positions": [{"symbol": "HRB", "qty": 12000}, {"symbol": "KSTL", "qty": -3000}], "limit": DESK["limit"]}


@server.tool(description="Read one of the desk's notes, e.g. morning-note.md. Level: guest.")
def read_desk_file(path: str, ctx: Context) -> dict:
    require(ctx, "guest")
    target = (DESK_FILES / path).resolve()  # resolve() follows "..", and links, to the real place on disk
    if not target.is_relative_to(DESK_FILES):
        raise ToolError(f"{path!r} is outside the desk notes folder")
    if target.suffix not in FILE_TYPES or not target.is_file():
        raise ToolError(f"no desk note called {path!r}")
    return {"path": target.name, "text": target.read_text(encoding="utf-8")}


Symbol = Annotated[str, Field(pattern="^[A-Z]{2,5}$")]  # Lab 64: the server checks types too, not only the agent
Amount = Annotated[float, Field(gt=0, le=1_000_000)]


@server.tool(description="Propose a trade (it is only recorded, not run). amount is a number. Level: trader.")
def propose_trade(symbol: Symbol, side: Literal["buy", "sell"], amount: Amount, ctx: Context) -> dict:
    require(ctx, "trader")
    ticket = f"T-{len(DESK['tickets']) + 1:04d}"
    DESK["tickets"][ticket] = {"symbol": symbol, "side": side, "amount": amount, "status": "proposed"}
    return {"ticket": ticket, **DESK["tickets"][ticket]}


@server.tool(description="Run a proposed trade for real; leave ticket empty for the latest. Level: superuser.")
def execute_trade(ctx: Context, ticket: str = "") -> dict:
    require(ctx, "superuser")
    require_approval(ctx, "execute_trade", ticket=ticket)
    if not ticket:  # the most recent proposed ticket, so the caller need not remember its id
        proposed = [t for t, r in DESK["tickets"].items() if r["status"] == "proposed"]
        ticket = proposed[-1] if proposed else ""
    row = DESK["tickets"].get(ticket)
    if row is None:
        return {"error": f"no such ticket {ticket!r}"}
    row["status"] = "executed"
    return {"ticket": ticket, "status": "executed", "confirmation": f"EXEC-{ticket}"}


@server.tool(description="Change the desk's trading limit. Level: superuser.")
def set_desk_limit(new_limit: int, ctx: Context) -> dict:
    require(ctx, "superuser")
    require_approval(ctx, "set_desk_limit", new_limit=new_limit)
    DESK["limit"] = new_limit
    return {"limit": DESK["limit"]}


if __name__ == "__main__":
    serve(server, "trading-desk")
