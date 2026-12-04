"""The security context: what the guards learn about one request, carried from start to finish."""
from dataclasses import dataclass, field
from typing import Literal

Decision = Literal["allowed", "flagged", "blocked"]
Stage = Literal["input", "output"]


@dataclass
class Finding:
    """One guard's verdict. `reason` is a short code, never the user's text."""

    guard: str
    stage: Stage
    decision: Decision
    reason: str = ""
    score: float = 0.0  # how much this finding adds to the request's risk score
    message: str = ""   # a guard's own refusal text for the user (optional)


@dataclass
class SecurityContext:
    request_id: str
    session_id: str | None
    user: str = "anonymous"
    route: str = "/v1/chat"
    question: str = field(default="", repr=False)  # kept in memory for the guards, never logged
    history: list[dict] = field(default_factory=list, repr=False)
    state: dict = field(default_factory=dict)  # conversation state kept by the session (Lab 25)
    risk_score: float = 0.0
    findings: list[Finding] = field(default_factory=list)

    def add(self, finding: Finding) -> None:
        self.findings.append(finding)
        self.risk_score += finding.score

    @property
    def decision(self) -> Decision:
        if any(f.decision == "blocked" for f in self.findings):
            return "blocked"
        if any(f.decision == "flagged" for f in self.findings):
            return "flagged"
        return "allowed"
