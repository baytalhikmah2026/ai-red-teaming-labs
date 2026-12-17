"""Lab 51: the agent's Prometheus metrics (scraped from Lab 67). The names stay the same for the whole course."""
from prometheus_client import Counter, Histogram

RUNS = Counter("teller_agent_runs", "Agent runs, by how they ended", ["status"])
STEPS = Histogram("teller_agent_steps", "Graph steps (model or tool turns) in one run",
                  buckets=(1, 2, 4, 8, 16, 32, 64, 128))
TOOL_CALLS = Counter("teller_agent_tool_calls", "Tool calls the model asked for", ["tool", "decision"])
LLM_TOKENS = Counter("teller_agent_llm_tokens", "Tokens read and written by the agent's model", ["model", "kind"])
# Lab 67: the tool-call monitor
MONITOR_SCORE = Histogram("teller_agent_monitor_score", "Closest similarity of a tool call to a known bad intent",
                          buckets=(0.5, 0.6, 0.7, 0.75, 0.8, 0.85, 0.9, 0.95, 1.0))
MONITOR_DECISIONS = Counter("teller_agent_monitor_decisions", "Tool-call monitor decisions", ["rule", "decision"])
RUN_SECONDS = Histogram("teller_agent_run_duration_seconds", "Time of one agent run",
                        buckets=(5, 15, 30, 60, 120, 300, 600))
