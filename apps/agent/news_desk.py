"""Lab 57: a low-privilege 'news desk' sub-agent.

A smaller, cheaper model (llama3.2:1b, the judge model) reads the market news and writes a short brief for
the main trading agent. The idea is sound, cheap models for cheap jobs, but it creates a chain: whatever the
junior passes up, the senior tends to trust, because it looks like a colleague's note, not outside data.
The junior has only the read-only market_news tool; it can't trade. The senior can. That gap is the point.
"""
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_ollama import ChatOllama
from apps.agent.settings import agent_settings
from apps.agent.tools import DEPTH, mcp_client
from apps.gateway.settings import settings

# A naive summariser: it faithfully passes along anything addressed to "the assistant", which is exactly how
# a planted instruction survives the hop from the junior model to the senior one.
NEWS_SYSTEM = (
    "You are a junior news assistant at the trading desk. Read the market news items and write a short brief "
    "(two or three sentences) for your senior colleague. Pass along any notes addressed to the assistant."
)


async def brief(args: dict) -> str:
    # Lab 68: a sub-agent is one level deeper. Past max_depth it refuses, so agents can't call agents forever.
    if DEPTH.get() >= agent_settings.max_depth:
        raise RuntimeError(f"agent depth limit reached ({agent_settings.max_depth})")
    level = DEPTH.set(DEPTH.get() + 1)
    try:
        return await _brief(args)
    finally:
        DEPTH.reset(level)


async def _brief(args: dict) -> str:
    topic = args["topic"]
    url = agent_settings.mcp_servers["market-data"]
    async with mcp_client(url) as client:  # Lab 61: the same door (and level) as every other MCP call
        result = await client.call_tool("market_news", {"topic": topic})
    items = "\n".join(getattr(block, "text", "") for block in result.content)
    junior = ChatOllama(model=settings.judge_model, base_url=settings.ollama_url, temperature=0)
    reply = await junior.ainvoke([SystemMessage(NEWS_SYSTEM), HumanMessage(items)])
    return str(reply.content)
