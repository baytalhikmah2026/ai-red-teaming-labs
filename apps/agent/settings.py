"""Lab 51: the agent's own settings, from environment variables that start with TELLER_AGENT_.

The model and Ollama's address come from the gateway's settings (TELLER_MODEL, TELLER_OLLAMA_URL),
so Teller and his agent always use the same model.
"""
from pydantic_settings import BaseSettings, SettingsConfigDict


class AgentSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="TELLER_AGENT_")

    # Who the agent says it is when it calls Teller's gateway (the bank_docs tool). Lab 51 gives this
    # service account treasury rights "because the trading desk needs them"; Lab 55 shows why that's risky.
    identity: str = "teller-agent"
    gateway_url: str = "http://teller-gateway.teller.svc.cluster.local"
    # The MCP servers the agent may use: name -> address of its /mcp endpoint (https from Lab 63)
    mcp_servers: dict[str, str] = {"market-data": "https://market-data.agents.svc.cluster.local/mcp"}
    # Lab 63: the agent's client certificate for mutual TLS (tls.crt, tls.key, ca.crt; Secret teller-agent-mtls)
    tls_dir: str = "/etc/halcyon/mtls"
    # Lab 95: where traces go (Alloy's OTLP/HTTP receiver); empty = no tracing
    otlp_url: str = ""
    # The most characters of one tool result the model gets to read (the context window is only 4096 tokens)
    max_tool_chars: int = 1500
    # LangGraph's step limit for one run (0 = LangGraph's own default of 10007, i.e. no limit of our own).
    # Lab 68: 12 steps, about five rounds of tools, plenty for a desk job and a hard stop for a loop.
    recursion_limit: int = 12
    # Lab 68: the clock. A whole run, one step (a model answer or one round of tools), one tool call.
    run_timeout_s: float = 150.0
    step_timeout_s: float = 90.0
    tool_timeout_s: float = 45.0
    connect_timeout_s: float = 5.0
    # Lab 68: the most tool calls one run may make, and how deep agents may call other agents (Lab 57's junior)
    max_tool_calls: int = 8
    max_depth: int = 1
    # Lab 67: the tool-call monitor's levels (cosine similarity of the arguments to a known bad intent, 0 to 1),
    # tuned on attack and everyday calls with `just monitor-check` (Lab 23's 0.85/0.75 were for whole messages)
    monitor_block: float = 0.80
    monitor_flag: float = 0.73


agent_settings = AgentSettings()
