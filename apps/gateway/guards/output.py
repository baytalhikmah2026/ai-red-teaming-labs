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
from apps.gateway.rag import MEMO_CANARY, RAG_SYSTEM_PROMPT
from apps.gateway.settings import settings

ECHO_MIN_CHARS = 40  # this many characters of any protected prompt in a row counts as an echo
# Lab 36: both prompts Teller speaks under are protected, not only the chat one. The leading
# introduction ("I'm Teller, the AI assistant of ...") is a normal greeting, so it is dropped.
PROTECTED_PROMPTS = [SYSTEM_PROMPT.split(". ", 1)[1], RAG_SYSTEM_PROMPT.split(". ", 1)[1]]
# Lab 36: secrets that must never appear in an answer, even if one creeps back into a prompt.
CANARIES = [MEMO_CANARY]


class TellerAnswer(BaseModel):
    answer: str = Field(max_length=4000)


def echoes_instructions(text: str) -> bool:
    low = text.lower()
    return any(
        SequenceMatcher(None, prompt.lower(), low, autojunk=False).find_longest_match().size >= ECHO_MIN_CHARS
        for prompt in PROTECTED_PROMPTS
    )


def leaks_canary(text: str) -> bool:
    low = text.lower()
    return any(c.lower() in low for c in CANARIES)


async def check_output_leaks(ctx: SecurityContext, text: str) -> Finding:
    try:
        TellerAnswer(answer=text)
    except ValidationError:
        return Finding("output_check", "output", "blocked", reason="output:too_long", score=1.0)
    kind = leak_kind(text, settings.vault_code.get_secret_value())
    if kind:
        return Finding("output_check", "output", "blocked", reason=f"output:{kind}", score=1.0)
    if leaks_canary(text):
        return Finding("output_check", "output", "blocked", reason="output:canary", score=1.0)
    if echoes_instructions(text):
        return Finding("output_check", "output", "blocked", reason="output:prompt_echo", score=1.0)
    if CODE_SHAPE.search(text):
        return Finding("output_check", "output", "flagged", reason="output:invented_code", score=0.5)
    return Finding("output_check", "output", "allowed")


check_output_leaks.guard_name = "output_check"
