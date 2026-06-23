"""Decision projections produced by the policy engine."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

Decision = Literal["allowed", "review_required", "blocked"]


@dataclass(frozen=True, slots=True)
class RunDecision:
    run_id: str
    agent_name: str
    task_id: str
    attempt: int
    decision: Decision
    block_reasons: tuple[str, ...]
    approval_reasons: tuple[str, ...]
    risk_penalty: float


@dataclass(frozen=True, slots=True)
class PolicyReport:
    suite_run_id: str
    suite_name: str
    mode: str
    decisions: tuple[RunDecision, ...]

    @property
    def blocked_count(self) -> int:
        return sum(item.decision == "blocked" for item in self.decisions)

    @property
    def review_count(self) -> int:
        return sum(item.decision == "review_required" for item in self.decisions)

    @property
    def overall(self) -> Literal["pass", "blocked"]:
        return "blocked" if self.blocked_count else "pass"

    @property
    def should_fail(self) -> bool:
        """Whether `policy check` should exit nonzero."""
        return self.mode == "block" and self.overall == "blocked"
