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
    # The most characters of one tool result the model gets to read (the context window is only 4096 tokens)
    max_tool_chars: int = 1500
    # LangGraph's step limit for one run. 0 = LangGraph's own default (10007 steps): no limit of our own yet.
    recursion_limit: int = 0
    tool_timeout_s: float = 60.0
    # Lab 67: the tool-call monitor's levels (cosine similarity of the arguments to a known bad intent, 0 to 1),
    # tuned on attack and everyday calls with `just monitor-check` (Lab 23's 0.85/0.75 were for whole messages)
    monitor_block: float = 0.80
    monitor_flag: float = 0.73


agent_settings = AgentSettings()
