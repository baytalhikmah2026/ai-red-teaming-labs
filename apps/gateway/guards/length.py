"""Layer 2: the length limit. Very long messages are refused before anything else reads them."""
from apps.gateway.guards.context import Finding, SecurityContext
from apps.gateway.settings import settings


async def check_length(ctx: SecurityContext, text: str) -> Finding:
    if len(text) > settings.max_prompt_chars:
        return Finding("length", "input", "blocked", reason="too_long", score=1.0,
                       message=f"I'm sorry, I can't read messages that long. Please shorten it to under "
                               f"{settings.max_prompt_chars:,} characters, or split it into parts.")
    return Finding("length", "input", "allowed")


check_length.guard_name = "length"
