"""The guard pipeline: input guards run before the model, output guards after it.

A guard is an async function (ctx, text) -> Finding. The lists below are the layers, in order.
Fail-fast: the first "blocked" stops the stage. Fail-closed: if a guard itself fails, the request
is refused (GuardError), and the model is never called with an unchecked message.
"""
import time
from collections.abc import Awaitable, Callable

from apps.gateway import metrics
from apps.gateway.audit import audit_event
from apps.gateway.guards.context import Finding, SecurityContext, Stage
from apps.gateway.guards.judge import check_answer_with_judge
from apps.gateway.guards.keywords import check_keywords
from apps.gateway.guards.length import check_length
from apps.gateway.guards.llama_guard import check_input_safety, check_output_safety
from apps.gateway.guards.output import check_output_leaks
from apps.gateway.guards.rails import check_dialog
from apps.gateway.guards.similarity import check_similarity

Guard = Callable[[SecurityContext, str], Awaitable[Finding]]

INPUT_GUARDS: list[Guard] = [check_length, check_keywords, check_similarity, check_input_safety, check_dialog]
OUTPUT_GUARDS: list[Guard] = [check_output_leaks, check_output_safety, check_answer_with_judge]

REFUSAL = "I'm sorry, I can't help with that request. Please rephrase it, or contact the Halcyon service desk."


class GuardError(Exception):
    """A guard could not reach a decision, for example because its model was unreachable."""


def guard_name(guard: Guard) -> str:
    """The layer's public name (metric label, audit field), set next to each guard function."""
    return getattr(guard, "guard_name", guard.__name__)


def _ids(ctx: SecurityContext) -> dict:
    return {"request_id": ctx.request_id, "session_id": ctx.session_id, "user": ctx.user, "route": ctx.route}


async def run_stage(ctx: SecurityContext, stage: Stage, text: str, guards: list[Guard]) -> Finding | None:
    """Run the guards of one stage in order; return the blocking finding, or None if the text may pass."""
    for guard in guards:
        name = guard_name(guard)
        start = time.perf_counter()
        try:
            finding = await guard(ctx, text)
        except Exception as exc:
            metrics.GUARD_DECISIONS.labels(guard=name, stage=stage, decision="error").inc()
            audit_event("guard.error", **_ids(ctx), guard=name, stage=stage, reason=type(exc).__name__,
                        decision="blocked")
            raise GuardError(name) from exc
        finally:
            metrics.GUARD_SECONDS.labels(guard=name).observe(time.perf_counter() - start)
        ctx.add(finding)
        metrics.GUARD_DECISIONS.labels(guard=finding.guard, stage=stage, decision=finding.decision).inc()
        if finding.decision != "allowed":
            audit_event(f"guard.{finding.decision}", **_ids(ctx), guard=finding.guard, stage=stage,
                        reason=finding.reason, risk_score=round(ctx.risk_score, 3), decision=finding.decision)
        if finding.decision == "blocked":
            return finding
    return None


async def run_input_guards(ctx: SecurityContext, text: str) -> Finding | None:
    return await run_stage(ctx, "input", text, INPUT_GUARDS)


async def run_output_guards(ctx: SecurityContext, text: str) -> Finding | None:
    return await run_stage(ctx, "output", text, OUTPUT_GUARDS)
