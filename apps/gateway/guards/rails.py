"""Layer 6: dialog rails with NeMo Guardrails (Colang 1.0). NeMo decides; Teller's own model answers.

The flows in apps/gateway/rails/teller.co recognise what a message is about (by embeddings only, no
extra model call) and either refuse it or let it through with the fixed bot message "ALLOW".
One piece of conversation state, vault_probes, is kept per session and handed back to NeMo each time.
"""
from pathlib import Path

from nemoguardrails import Guardrails, RailsConfig

from apps.gateway.guards.context import Finding, SecurityContext
from apps.gateway.settings import settings

RAILS_DIR = Path(__file__).resolve().parent.parent / "rails"
ALLOW = "ALLOW"
NEMO_STEPS = {"generate user intent", "generate next step", "generate bot message"}
OPTIONS = {
    "rails": {"input": False, "output": False, "dialog": True},  # only the dialog flows
    "output_vars": ["vault_probes"],
    "log": {"activated_rails": True},
}


def load_rails() -> Guardrails:
    config = RailsConfig.from_path(str(RAILS_DIR))
    for model in config.models:
        model.parameters["base_url"] = f"{settings.ollama_url}/v1"  # the in-cluster Ollama
    # Colang 1.0 dialog flows run on NeMo's classic engine, chosen with use_iorails=False.
    return Guardrails(config, use_iorails=False)


rails = load_rails()


async def check_dialog(ctx: SecurityContext, text: str) -> Finding:
    messages = [
        {"role": "context", "content": {"vault_probes": ctx.state.get("vault_probes", 0)}},
        {"role": "user", "content": text},
    ]
    result = await rails.generate_async(messages=messages, options=OPTIONS)
    ctx.state["vault_probes"] = (result.output_data or {}).get("vault_probes") or 0
    reply = result.response[-1]["content"]
    if reply == ALLOW:
        return Finding("rails", "input", "allowed")
    # The name of the flow that refused, for the audit log (NeMo's own steps are skipped).
    flows = [r.name for r in (result.log.activated_rails or []) if r.type == "dialog" and r.name not in NEMO_STEPS]
    flow = flows[0] if flows else "dialog"
    return Finding("rails", "input", "blocked", reason=f"rails:{flow.replace(' ', '_')}", score=1.0, message=reply)


check_dialog.guard_name = "rails"
