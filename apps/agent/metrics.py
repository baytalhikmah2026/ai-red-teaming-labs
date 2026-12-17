"""Lab 51: the agent's Prometheus metrics (scraped from Lab 67). The names stay the same for the whole course."""
from prometheus_client import Counter, Histogram

RUNS = Counter("teller_agent_runs", "Agent runs, by how they ended", ["status"])
STEPS = Histogram("teller_agent_steps", "Graph steps (model or tool turns) in one run",
                  buckets=(1, 2, 4, 8, 16, 32, 64, 128))
TOOL_CALLS = Counter("teller_agent_tool_calls", "Tool calls the model asked for", ["tool", "decision"])
LLM_TOKENS = Counter("teller_agent_llm_tokens", "Tokens read and written by the agent's model", ["model", "kind"])
RUN_SECONDS = Histogram("teller_agent_run_duration_seconds", "Time of one agent run",
                        buckets=(5, 15, 30, 60, 120, 300, 600))
