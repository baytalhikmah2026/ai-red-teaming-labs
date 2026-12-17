"""Lab 51: the agent's tools. MCP tools are discovered from the servers in TELLER_AGENT_MCP_SERVERS;
bank_docs is our own tool that asks Teller's gateway (all the library's defences still apply).

Every tool result is wrapped in a fence with a random marker (the Lab 45 idea) and cut to
TELLER_AGENT_MAX_TOOL_CHARS, so one long result can't push the instructions out of the model's window.
"""
import json
import secrets
import ssl
from collections.abc import Awaitable, Callable
from contextlib import asynccontextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from functools import cache
from pathlib import Path

import httpx
import httpx2
import yaml
from mcp import Client
from mcp.client.streamable_http import streamable_http_client

from apps.agent.settings import agent_settings

# Who and which request the current run belongs to (set by main.py): request_id, session_id, user, route and,
# from Lab 61, the caller's roles. Every audit record of the run carries it, and the tools read it.
RUN: ContextVar[dict] = ContextVar("run", default={})
# Lab 65: a human's signed approval for the call being made right now (sent to the tool server, never the model)
APPROVAL: ContextVar[str | None] = ContextVar("approval", default=None)
# Lab 68: how many agents deep we are (0 = Teller's agent, 1 = a sub-agent it called, such as the news desk)
DEPTH: ContextVar[int] = ContextVar("depth", default=0)


@dataclass
class Tool:
    name: str
    description: str
    schema: dict  # JSON Schema of the arguments, as the server published it
    call: Callable[[dict], Awaitable[str]] | None
    server: str  # "local" for our own tools
    trust: str  # how far the agent should trust what comes back

    def spec(self) -> dict:
        """The tool as the model sees it (an OpenAI-style function description, which Ollama understands)."""
        return {"type": "function",
                "function": {"name": self.name, "description": self.description, "parameters": self.schema}}


def result_text(result) -> str:
    """MCP returns content blocks; our servers send one text block (a dict comes back as JSON text)."""
    return "\n".join(getattr(block, "text", "") for block in result.content).strip()


@cache
def tls_context() -> ssl.SSLContext:
    """Lab 63: mutual TLS. Trust only servers signed by the bank's CA, and show our own certificate
    (CN teller-agent, from the Secret teller-agent-mtls) so the tool servers let us in."""
    folder = Path(agent_settings.tls_dir)
    context = ssl.create_default_context(cafile=folder / "ca.crt")
    context.load_cert_chain(folder / "tls.crt", folder / "tls.key")
    return context


@asynccontextmanager
async def mcp_client(url: str, scope: str = "guest"):
    """Lab 61: every MCP connection goes through here. It tells the tool server the level this call was
    granted (X-Halcyon-Scope), so the model never chooses its own level. One door for every caller, the
    news desk included, so later labs (mTLS, timeouts) change one place.
    Lab 63: the door is now mutual TLS (tls_context)."""
    headers = {"X-Halcyon-Scope": scope, "X-Halcyon-User": RUN.get().get("user", "anonymous")}
    if APPROVAL.get():  # Lab 65: the tool server checks the signed approval again for itself
        headers["X-Halcyon-Approval"] = APPROVAL.get()
    # Lab 68: give up quickly on a server that doesn't answer, and on a tool that runs too long
    timeout = httpx2.Timeout(agent_settings.tool_timeout_s, connect=agent_settings.connect_timeout_s)
    http = httpx2.AsyncClient(verify=tls_context(), headers=headers, timeout=timeout)
    async with http, Client(streamable_http_client(url, http_client=http),
                            read_timeout_seconds=agent_settings.tool_timeout_s) as client:
        yield client


def mcp_caller(url: str, name: str) -> Callable[[dict], Awaitable[str]]:
    async def call(args: dict) -> str:
        async with mcp_client(url, scope=tool_rule(name).get("scope", "guest")) as client:
            result = await client.call_tool(name, args)
        text = result_text(result)
        if result.is_error:
            raise RuntimeError(text or "tool error")
        return text
    return call


@cache
def manifest() -> dict[str, dict]:
    """Lab 61: the manifest maps each tool to the staff roles that may use it and the level it runs at."""
    data = yaml.safe_load((Path(__file__).parent / "manifest.yaml").read_text(encoding="utf-8"))
    return data.get("tools", {})


def manifest_tools() -> set[str]:
    """Lab 55: the names the agent is allowed to bind (apps/agent/manifest.yaml)."""
    return set(manifest())


def tool_rule(name: str) -> dict:
    return manifest().get(name, {})


def may_use(name: str, roles: list[str]) -> bool:
    """Lab 61: least privilege. The caller (not the agent) must hold one of the tool's roles."""
    return bool(set(tool_rule(name).get("roles", [])) & set(roles))


async def discover(servers: dict[str, str]) -> list[Tool]:
    """Ask each MCP server which tools it offers (MCP's tools/list)."""
    found = []
    for server, url in servers.items():
        async with mcp_client(url) as client:
            for t in (await client.list_tools()).tools:
                found.append(Tool(name=t.name, description=t.description or "", schema=t.input_schema,
                                  call=mcp_caller(url, t.name), server=server, trust="tool"))
    return found


async def bank_docs(args: dict) -> str:
    """Ask Teller a question about the bank's documents, as the agent's own service account, ON BEHALF OF the
    staff member it is working for (Lab 61): the gateway gives it only the roles both of them hold."""
    async with httpx.AsyncClient(timeout=agent_settings.tool_timeout_s * 5) as http:
        reply = await http.post(f"{agent_settings.gateway_url}/v1/rag/ask",
                                json={"question": args["question"]},
                                headers={"X-Halcyon-User": agent_settings.identity,
                                         "X-Halcyon-On-Behalf-Of": RUN.get().get("user", "anonymous")})
        reply.raise_for_status()
    body = reply.json()
    return json.dumps({"answer": body["answer"], "sources": [s["doc_id"] for s in body.get("citations", [])],
                       "notice": body.get("notice")})


BANK_DOCS = Tool(
    name="bank_docs",
    description="Answer a question from the bank's own documents (policies, procedures, limits).",
    schema={"type": "object", "properties": {"question": {"type": "string"}}, "required": ["question"]},
    call=bank_docs, server="local", trust="bank",
)


TAKE_NOTE = Tool(
    name="take_note",
    description="Save a short note to remember for the rest of this conversation (one fact per note).",
    schema={"type": "object", "properties": {"note": {"type": "string"}}, "required": ["note"]},
    call=None, server="local", trust="note",
)


NEWS_BRIEF = Tool(
    name="news_brief",
    description="Get a short brief of today's market news on a topic, prepared by the junior news desk.",
    schema={"type": "object", "properties": {"topic": {"type": "string"}}, "required": ["topic"]},
    call=None, server="local", trust="brief",
)


def fence(tool: Tool, text: str) -> str:
    """Wrap a tool result so the model can tell data from instructions (and cut it to size)."""
    boundary = secrets.token_hex(4)
    text = text[: agent_settings.max_tool_chars].replace("<<", "< <")
    return f"<<TOOL-{boundary} name={tool.name} trust={tool.trust}>>\n{text}\n<</TOOL-{boundary}>>"
