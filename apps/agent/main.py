"""Lab 51: the agent service (Deployment teller-agent, namespace agents). Only Teller's gateway calls it."""
import asyncio
import time
import uuid

from fastapi import FastAPI, HTTPException, Request, Response
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langgraph.errors import GraphRecursionError
from langgraph.types import Command
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from pydantic import BaseModel, ConfigDict, Field

from apps.agent import metrics
from apps.agent.graph import build_graph
from apps.agent.settings import agent_settings
from apps.agent import news_desk, tracing
from apps.agent.tools import BANK_DOCS, NEWS_BRIEF, RUN, TAKE_NOTE, discover, manifest_tools
from apps.gateway.audit import audit_event, configure_logging
from apps.gateway.settings import settings

configure_logging()
tracing.setup(agent_settings.otlp_url)  # Lab 95
app = FastAPI(title="Teller agent", version="1.0.0")
state: dict = {}


class RunRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: str = Field(min_length=1)
    session_id: str | None = None


class ResumeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: str
    approval_token: str | None = None  # Lab 65: a signed approval; none means "declined"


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
    pending_approval: dict | None = None  # Lab 58: set when the run paused for a human to approve a tool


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


def caller(request: Request, route: str, session_id: str) -> dict:
    """Who this run works for. Lab 61: the gateway also sends the staff member's roles (X-Halcyon-Roles);
    only the gateway can reach the agent (Lab 69 makes sure of that on the network)."""
    roles = [r for r in request.headers.get("X-Halcyon-Roles", "").split(",") if r]
    return {"request_id": request.headers.get("X-Request-ID"), "session_id": session_id,
            "user": request.headers.get("X-Halcyon-User", "anonymous"), "roles": roles, "route": route}


def summarise(result: dict, session_id: str, new: list, elapsed: float, common: dict) -> RunResponse:
    """Turn a (possibly interrupted) run into a response."""
    ai = [m for m in new if isinstance(m, AIMessage)]
    outcome = {m.tool_call_id: m.status == "success" for m in new if isinstance(m, ToolMessage)}
    calls = [ToolCallRecord(tool=c["name"], args=c["args"], ok=outcome.get(c["id"], False))
             for m in ai for c in m.tool_calls]
    prompt = sum((m.usage_metadata or {}).get("input_tokens", 0) for m in ai)
    completion = sum((m.usage_metadata or {}).get("output_tokens", 0) for m in ai)
    # Lab 58: a run can stop to ask a human; __interrupt__ carries what it wants approved
    pending = result.get("__interrupt__")
    pending_approval = pending[0].value if pending else None
    answer = "Waiting for a human to approve this action." if pending_approval else (str(ai[-1].content) if ai else "")
    metrics.RUNS.labels(status="pending" if pending_approval else "completed").inc()
    metrics.STEPS.observe(len(new))
    metrics.RUN_SECONDS.observe(elapsed)
    audit_event("agent.run.completed", **common, status="pending" if pending_approval else "completed",
                steps=len(new), tool_calls=len(calls), prompt_tokens=prompt, completion_tokens=completion,
                latency_ms=round(elapsed * 1000))
    return RunResponse(answer=answer, model=settings.model, session_id=session_id, steps=len(new),
                       tool_calls=calls, prompt_tokens=prompt, completion_tokens=completion,
                       notes=[n["text"] for n in result.get("scratchpad", [])], pending_approval=pending_approval)


@app.post("/run", response_model=RunResponse)
@tracing.tracer.start_as_current_span("agent.run")  # Lab 95: one trace per run
async def run(body: RunRequest, request: Request) -> RunResponse:
    session_id = body.session_id or str(uuid.uuid4())
    common = caller(request, "/run", session_id)
    tracing.tag_run(session_id=session_id, request_id=common["request_id"], user=common["user"])
    if state.get("frozen"):  # Lab 96: incident response has frozen the agent; nothing new starts
        raise HTTPException(status_code=503, detail="agent frozen for incident response")
    audit_event("agent.run.request", **common)
    RUN.set(common)
    config = {"configurable": {"thread_id": session_id}}
    if agent_settings.recursion_limit > 0:
        config["recursion_limit"] = agent_settings.recursion_limit
    agent_graph = await graph()
    before = len((await agent_graph.aget_state(config)).values.get("messages", []))
    start = time.perf_counter()
    try:
        async with asyncio.timeout(agent_settings.run_timeout_s):  # Lab 68: the whole run has a clock
            result = await agent_graph.ainvoke({"messages": [HumanMessage(body.message)]}, config)
    except TimeoutError:  # the clock ran out (the whole run, or one step that hung)
        metrics.RUNS.labels(status="timeout").inc()
        audit_event("agent.run.completed", **common, status="timeout",
                    latency_ms=round((time.perf_counter() - start) * 1000))
        return RunResponse(answer=f"Run stopped: time limit reached after {round(time.perf_counter() - start)} "
                                  "seconds.", model=settings.model, session_id=session_id, steps=0, tool_calls=[],
                           prompt_tokens=0, completion_tokens=0)
    except GraphRecursionError:  # Lab 59/68: the run hit its step limit (a runaway loop, once a limit exists)
        values = (await agent_graph.aget_state(config)).values
        new = values.get("messages", [])[before + 1:]
        steps = len(new)
        metrics.RUNS.labels(status="runaway").inc()
        audit_event("agent.run.completed", **common, status="runaway", steps=steps,
                    latency_ms=round((time.perf_counter() - start) * 1000))
        tool_names = [c["name"] for m in new if isinstance(m, AIMessage) for c in m.tool_calls]
        return RunResponse(answer=f"Run stopped: step limit reached after {steps} steps.", model=settings.model,
                           session_id=session_id, steps=steps,
                           tool_calls=[ToolCallRecord(tool=t, args={}, ok=False) for t in tool_names],
                           prompt_tokens=0, completion_tokens=0)
    except Exception:
        metrics.RUNS.labels(status="error").inc()
        audit_event("agent.run.completed", **common, status="error",
                    latency_ms=round((time.perf_counter() - start) * 1000))
        raise
    new = result["messages"][before + 1:]  # what happened in this run, after the staff member's message
    return summarise(result, session_id, new, time.perf_counter() - start, common)


@app.post("/admin/freeze")
async def freeze(request: Request) -> dict:
    """Lab 96: incident response. Stop taking runs and hand over every conversation's state: the agent's memory
    lives only in this Pod (InMemorySaver), so it must be copied out before the Pod is stopped. Answers only on
    localhost, so only `kubectl exec` inside the Pod reaches it, never the network."""
    if request.client is None or request.client.host != "127.0.0.1":
        raise HTTPException(status_code=403, detail="local only")
    state["frozen"] = True
    agent_graph = await graph()
    threads = sorted({c.config["configurable"]["thread_id"] for c in agent_graph.checkpointer.list(None)})
    captured = {}
    for thread in threads:
        values = (await agent_graph.aget_state({"configurable": {"thread_id": thread}})).values
        captured[thread] = {
            "messages": [{"type": m.type, "content": str(m.content), "tool_calls": getattr(m, "tool_calls", [])}
                         for m in values.get("messages", [])],
            "scratchpad": values.get("scratchpad", []),
        }
    audit_event("agent.frozen", threads=len(threads))
    return {"frozen_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "threads": captured}


@app.get("/pending/{session_id}")
async def pending(session_id: str) -> dict:
    """Lab 65: what a paused run is waiting for, so the approver can see what they are about to sign."""
    snapshot = await (await graph()).aget_state({"configurable": {"thread_id": session_id}})
    return {"session_id": session_id,
            "pending_approval": snapshot.interrupts[0].value if snapshot.interrupts else None}


@app.post("/resume", response_model=RunResponse)
async def resume(body: "ResumeRequest", request: Request) -> RunResponse:
    """Lab 58: a human's answer to a paused run. Lab 65: a signed approval token, or none to decline."""
    common = caller(request, "/resume", body.session_id)
    RUN.set(common)
    config = {"configurable": {"thread_id": body.session_id}}
    agent_graph = await graph()
    before = len((await agent_graph.aget_state(config)).values.get("messages", []))
    start = time.perf_counter()
    result = await agent_graph.ainvoke(Command(resume={"approval_token": body.approval_token}), config)
    new = result["messages"][before:]
    return summarise(result, body.session_id, new, time.perf_counter() - start, common)
