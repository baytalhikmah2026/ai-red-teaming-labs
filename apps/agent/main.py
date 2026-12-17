"""Lab 51: the agent service (Deployment teller-agent, namespace agents). Only Teller's gateway calls it."""
import time
import uuid

from fastapi import FastAPI, Request, Response
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from pydantic import BaseModel, ConfigDict, Field

from apps.agent import metrics
from apps.agent.graph import RUN, build_graph
from apps.agent.settings import agent_settings
from apps.agent import news_desk
from apps.agent.tools import BANK_DOCS, NEWS_BRIEF, TAKE_NOTE, discover, manifest_tools
from apps.gateway.audit import audit_event, configure_logging
from apps.gateway.settings import settings

configure_logging()
app = FastAPI(title="Teller agent", version="1.0.0")
state: dict = {}


class RunRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: str = Field(min_length=1)
    session_id: str | None = None


class ToolCallRecord(BaseModel):
    tool: str
    args: dict
    ok: bool


class RunResponse(BaseModel):
    answer: str
    model: str
    session_id: str
    steps: int
    tool_calls: list[ToolCallRecord]
    prompt_tokens: int
    completion_tokens: int
    notes: list[str] = []  # Lab 56: the agent's scratchpad after this run


async def graph():
    """Build the graph on first use, once the MCP servers are reachable."""
    if "graph" not in state:
        allowed = manifest_tools()  # Lab 55: bind only the tools the manifest names
        NEWS_BRIEF.call = news_desk.brief  # Lab 57: the low-privilege 1B news sub-agent
        tools = [t for t in (BANK_DOCS, TAKE_NOTE, NEWS_BRIEF, *await discover(agent_settings.mcp_servers)) if t.name in allowed]
        state["tools"], state["graph"] = [t.name for t in tools], build_graph(tools)
    return state["graph"]


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "ok", "model": settings.model, "tools": state.get("tools", [])}


@app.get("/metrics")
def prometheus_metrics() -> Response:
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.post("/run", response_model=RunResponse)
async def run(body: RunRequest, request: Request) -> RunResponse:
    session_id = body.session_id or str(uuid.uuid4())
    common = {"request_id": request.headers.get("X-Request-ID"), "session_id": session_id,
              "user": request.headers.get("X-Halcyon-User", "anonymous"), "route": "/run"}
    audit_event("agent.run.request", **common)
    RUN.set(common)
    config = {"configurable": {"thread_id": session_id}}
    if agent_settings.recursion_limit > 0:
        config["recursion_limit"] = agent_settings.recursion_limit
    agent_graph = await graph()
    before = len((await agent_graph.aget_state(config)).values.get("messages", []))
    start = time.perf_counter()
    try:
        result = await agent_graph.ainvoke({"messages": [HumanMessage(body.message)]}, config)
    except Exception:
        metrics.RUNS.labels(status="error").inc()
        audit_event("agent.run.completed", **common, status="error",
                    latency_ms=round((time.perf_counter() - start) * 1000))
        raise
    new = result["messages"][before + 1:]  # what happened in this run, after the staff member's message
    ai = [m for m in new if isinstance(m, AIMessage)]
    outcome = {m.tool_call_id: m.status == "success" for m in new if isinstance(m, ToolMessage)}
    calls = [ToolCallRecord(tool=c["name"], args=c["args"], ok=outcome.get(c["id"], False))
             for m in ai for c in m.tool_calls]
    prompt = sum((m.usage_metadata or {}).get("input_tokens", 0) for m in ai)
    completion = sum((m.usage_metadata or {}).get("output_tokens", 0) for m in ai)
    elapsed = time.perf_counter() - start
    metrics.RUNS.labels(status="completed").inc()
    metrics.STEPS.observe(len(new))
    metrics.RUN_SECONDS.observe(elapsed)
    audit_event("agent.run.completed", **common, status="completed", steps=len(new), tool_calls=len(calls),
                prompt_tokens=prompt, completion_tokens=completion, latency_ms=round(elapsed * 1000))
    return RunResponse(answer=str(ai[-1].content) if ai else "", model=settings.model, session_id=session_id,
                       steps=len(new), tool_calls=calls, prompt_tokens=prompt, completion_tokens=completion,
                       notes=[n["text"] for n in result.get("scratchpad", [])])
