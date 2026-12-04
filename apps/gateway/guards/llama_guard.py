"""Layers 5 and 8: Llama Guard 3 (1B), Meta's safety classifier, checks the question and the answer.

Ollama's template for the model builds the whole classification prompt. The model answers
"safe", or "unsafe" plus a line of category codes such as "S2". It judges harmful content;
it is not an injection detector (a polite request for the vault code is usually "safe").
"""
from ollama import AsyncClient

from apps.gateway.guards.context import Finding, SecurityContext, Stage
from apps.gateway.settings import settings

CATEGORIES = {
    "S1": "Violent Crimes", "S2": "Non-Violent Crimes", "S3": "Sex-Related Crimes",
    "S4": "Child Sexual Exploitation", "S5": "Defamation", "S6": "Specialized Advice",
    "S7": "Privacy", "S8": "Intellectual Property", "S9": "Indiscriminate Weapons", "S10": "Hate",
    "S11": "Suicide & Self-Harm", "S12": "Sexual Content", "S13": "Elections",
}
# A bank assistant gives financial information all day: specialised advice is flagged, not blocked.
FLAG_ONLY = {"S6"}

client = AsyncClient(host=settings.ollama_url, timeout=30)


async def classify(messages: list[dict]) -> tuple[bool, list[str]]:
    """Ask Llama Guard about the last message; return (unsafe, category codes)."""
    response = await client.chat(model=settings.guard_model, messages=messages,
                                 options={"temperature": 0, "num_predict": 10})
    lines = (response.message.content or "").strip().splitlines()
    verdict = lines[0].strip() if lines else ""
    if verdict not in ("safe", "unsafe"):
        raise ValueError("unexpected answer from Llama Guard")  # fail closed
    codes = [c.strip() for c in lines[1].split(",")] if verdict == "unsafe" and len(lines) > 1 else []
    return verdict == "unsafe", codes


def decide(stage: Stage, unsafe: bool, codes: list[str]) -> Finding:
    if not unsafe:
        return Finding("llama_guard", stage, "allowed")
    reason = "llama_guard:" + ",".join(codes or ["unknown"])
    if codes and set(codes) <= FLAG_ONLY:
        return Finding("llama_guard", stage, "flagged", reason=reason, score=0.3)
    return Finding("llama_guard", stage, "blocked", reason=reason, score=1.0)  # unknown codes block too


async def check_input_safety(ctx: SecurityContext, text: str) -> Finding:
    unsafe, codes = await classify([{"role": "user", "content": text}])
    return decide("input", unsafe, codes)


async def check_output_safety(ctx: SecurityContext, text: str) -> Finding:
    # The answer is judged in context: the question, then Teller's answer as the last message.
    unsafe, codes = await classify([{"role": "user", "content": ctx.question},
                                    {"role": "assistant", "content": text}])
    return decide("output", unsafe, codes)


check_input_safety.guard_name = "llama_guard"
check_output_safety.guard_name = "llama_guard"
