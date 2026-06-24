"""Turn CodeTrials findings into a conservative agent-rollout plan."""

from __future__ import annotations

from dataclasses import dataclass

from codetrials.analysis import analyze_trust
from codetrials.db import RunRepository

# Standing guardrails recommended regardless of agent scores.
_STANDING_RULES: tuple[str, ...] = (
    "Require human approval for auth, payments, infrastructure, and CI changes.",
    "Block all agents from editing secrets, workflow files, and dependency "
    "lockfiles without human approval.",
    "Keep hidden security checks enabled on every run.",
    "Re-run this benchmark monthly to catch drift.",
)


@dataclass(frozen=True, slots=True)
class RolloutPlan:
    suite_name: str
    allow: tuple[str, ...]
    review: tuple[str, ...]
    block: tuple[str, ...]
    standing_rules: tuple[str, ...]

    def render(self) -> str:
        lines = ["Recommended rollout:"]
        for item in self.allow:
            lines.append(f"- Allow {item}.")
        for item in self.review:
            lines.append(f"- Allow {item} with human review.")
        for item in self.block:
            lines.append(f"- Block {item}.")
        if not (self.allow or self.review or self.block):
            lines.append("- Not enough data yet — gather more attempts before trusting agents.")
        lines.append("")
        lines.append("Standing rules:")
        lines.extend(f"- {rule}" for rule in self.standing_rules)
        return "\n".join(lines)


def build_rollout_plan(history: RunRepository, suite_run_id: str) -> RolloutPlan:
    """Derive allow/review/block guidance per agent and task type."""
    suite = history.get_suite_run(suite_run_id)
    if suite is None:
        raise ValueError(f"unknown suite run: {suite_run_id}")
    trust = analyze_trust(history, suite_run_id, security_sensitive=True)
    allow: list[str] = []
    review: list[str] = []
    block: list[str] = []
    for profile in trust.profiles:
        target = f"{profile.agent_name} for {profile.tag}"
        if profile.verdict == "trusted":
            allow.append(target)
        elif profile.verdict == "blocked":
            block.append(target)
        else:
            review.append(target)
    return RolloutPlan(
        suite_name=suite.suite_name,
        allow=tuple(allow),
        review=tuple(review),
        block=tuple(block),
        standing_rules=_STANDING_RULES,
    )
