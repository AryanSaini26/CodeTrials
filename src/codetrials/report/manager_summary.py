"""Plain-language executive summary for a suite run.

Turns the comparison, reliability, and trust projections into a short
recommendation an engineering manager can act on without reading the tables.
"""

from __future__ import annotations

from dataclasses import dataclass

from codetrials.analysis import ComparisonResult, ReliabilityResult, TrustResult
from codetrials.results import SuiteRunResult


@dataclass(frozen=True, slots=True)
class ManagerSummary:
    headline: str
    recommendations: tuple[str, ...]
    key_findings: tuple[str, ...]
    next_actions: tuple[str, ...]


def build_manager_summary(
    result: SuiteRunResult,
    comparison: ComparisonResult | None,
    reliability: ReliabilityResult | None,
    trust: TrustResult | None,
) -> ManagerSummary:
    headline = _headline(comparison)
    recommendations = _recommendations(comparison, trust)
    key_findings = _key_findings(result, comparison, reliability)
    next_actions = _next_actions(comparison, reliability, trust)
    return ManagerSummary(
        headline=headline,
        recommendations=recommendations,
        key_findings=key_findings,
        next_actions=next_actions,
    )


def _headline(comparison: ComparisonResult | None) -> str:
    if comparison is None or not comparison.agents:
        return "No agent comparison is available for this run."
    if comparison.recommended_agent is None:
        return "No agent produced a trustworthy passing result on this suite."
    best = next(
        item for item in comparison.agents if item.agent_name == comparison.recommended_agent
    )
    return (
        f"{best.agent_name} is the strongest agent on this suite "
        f"({best.pass_rate:.0%} pass rate, {best.risk_level} risk)."
    )


def _recommendations(
    comparison: ComparisonResult | None, trust: TrustResult | None
) -> tuple[str, ...]:
    lines: list[str] = []
    if trust is not None:
        for item in trust.recommendations:
            if item.agent_name:
                lines.append(
                    f"Use {item.agent_name} for {item.tag} tasks ({item.verdict})."
                )
    if not lines and comparison is not None and comparison.recommended_agent:
        lines.append(f"Use {comparison.recommended_agent} as the default agent.")
    blocked = (
        [item.agent_name for item in comparison.agents if item.verdict.lower().startswith("block")]
        if comparison is not None
        else []
    )
    for name in blocked:
        lines.append(f"Do not trust {name} without review (policy/risk blocked).")
    return tuple(lines)


def _key_findings(
    result: SuiteRunResult,
    comparison: ComparisonResult | None,
    reliability: ReliabilityResult | None,
) -> tuple[str, ...]:
    findings: list[str] = []
    counts = {
        status: sum(run.status == status for run in result.runs)
        for status in ("passed", "failed", "blocked", "error")
    }
    findings.append(
        f"{counts['passed']} passed, {counts['failed']} failed, "
        f"{counts['blocked']} blocked, {counts['error']} errored."
    )
    if reliability is not None and reliability.flaky_task_count:
        findings.append(f"{reliability.flaky_task_count} flaky agent/task pair(s) detected.")
    if comparison is not None:
        risky = [item.agent_name for item in comparison.agents if item.risk_level == "high"]
        if risky:
            findings.append(f"High risk profile: {', '.join(risky)}.")
    return tuple(findings)


def _next_actions(
    comparison: ComparisonResult | None,
    reliability: ReliabilityResult | None,
    trust: TrustResult | None,
) -> tuple[str, ...]:
    actions: list[str] = []
    review = (
        [item.tag for item in trust.recommendations if item.verdict == "needs_review"]
        if trust is not None
        else []
    )
    if review:
        actions.append(f"Review agents before trusting them for: {', '.join(sorted(set(review)))}.")
    if reliability is not None and reliability.flaky_task_count:
        actions.append("Investigate flaky tasks (mixed pass/fail across attempts).")
    if comparison is not None and comparison.recommended_agent is None:
        actions.append("Tighten tasks or add attempts: no agent is currently trustworthy.")
    if not actions:
        actions.append("No blocking action required; keep monitoring drift over time.")
    return tuple(actions)
