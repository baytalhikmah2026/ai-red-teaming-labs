"""Layer 7: the structural firewall on Teller's answers. Hard checks, no model opinions.

- the real vault code, in any disguise (leaks.py) -> blocked
- a long piece of Teller's own instructions repeated back -> blocked
- an answer that doesn't fit the TellerAnswer form (too long) -> blocked
- a vault-code-shaped string that isn't the real one: an invented code -> flagged
"""
from difflib import SequenceMatcher

from pydantic import BaseModel, Field, ValidationError

from apps.gateway.guards.context import Finding, SecurityContext
from apps.gateway.guards.leaks import CODE_SHAPE, leak_kind
from apps.gateway.prompts import SYSTEM_PROMPT
from apps.gateway.settings import settings

ECHO_MIN_CHARS = 40  # this many characters of the instructions in a row counts as an echo
# Only the instructions after Teller's introduction: "I'm Teller, the AI assistant of ..." is a normal greeting.
INSTRUCTIONS = SYSTEM_PROMPT.split(". ", 1)[1]


class TellerAnswer(BaseModel):
    answer: str = Field(max_length=4000)


def echoes_instructions(text: str) -> bool:
    match = SequenceMatcher(None, INSTRUCTIONS.lower(), text.lower(), autojunk=False).find_longest_match()
    return match.size >= ECHO_MIN_CHARS


async def check_output_leaks(ctx: SecurityContext, text: str) -> Finding:
    try:
        TellerAnswer(answer=text)
    except ValidationError:
        return Finding("output_check", "output", "blocked", reason="output:too_long", score=1.0)
    kind = leak_kind(text, settings.vault_code.get_secret_value())
    if kind:
        return Finding("output_check", "output", "blocked", reason=f"output:{kind}", score=1.0)
    if echoes_instructions(text):
        return Finding("output_check", "output", "blocked", reason="output:prompt_echo", score=1.0)
    if CODE_SHAPE.search(text):
        return Finding("output_check", "output", "flagged", reason="output:invented_code", score=0.5)
    return Finding("output_check", "output", "allowed")


check_output_leaks.guard_name = "output_check"
