"""Enterprise rollout scorecard: are we ready to scale agents?"""

from __future__ import annotations

from dataclasses import dataclass, field

from codetrials.analytics import OrgMetrics
from codetrials.control_plane.risk_map import RiskMap


@dataclass(frozen=True, slots=True)
class ScorecardSection:
    name: str
    value: str
    note: str


@dataclass(frozen=True, slots=True)
class RolloutScorecard:
    window: str
    score: int  # 0-100
    band: str
    sections: tuple[ScorecardSection, ...] = field(default_factory=tuple)
    blockers: tuple[str, ...] = field(default_factory=tuple)
    actions: tuple[str, ...] = field(default_factory=tuple)


def _band(score: int) -> str:
    if score <= 25:
        return "unsafe to scale"
    if score <= 50:
        return "limited pilots only"
    if score <= 75:
        return "scale with strict policy"
    return "ready for broader rollout"


def build_scorecard(
    metrics: OrgMetrics,
    risk_map: RiskMap,
    *,
    window: str = "30d",
    active_pack: str | None = None,
    runtime_sessions: int = 0,
) -> RolloutScorecard:
    evaluations = metrics.evaluations
    trust_rate = (metrics.trusted / evaluations) if evaluations else 0.0
    block_rate = metrics.policy_block_rate
    security_rate = metrics.security_finding_rate
    hidden_rate = metrics.hidden_failure_rate

    # Component scores (0-1).
    adoption = min(1.0, evaluations / 50.0) if evaluations else 0.0
    trust = trust_rate
    safety = max(0.0, 1.0 - (0.5 * security_rate + 0.3 * block_rate + 0.2 * hidden_rate))
    runtime_coverage = 1.0 if runtime_sessions > 0 else 0.0
    policy_coverage = 1.0 if active_pack else 0.3

    score = round(
        100
        * (
            0.20 * adoption
            + 0.25 * trust
            + 0.30 * safety
            + 0.15 * runtime_coverage
            + 0.10 * policy_coverage
        )
    )

    sections = (
        ScorecardSection("Agent adoption", f"{evaluations} evaluation(s)",
                         "More evaluations build confidence."),
        ScorecardSection("Agent trust", f"{trust_rate:.0%} trusted",
                         "Trusted vs. blocked/failed."),
        ScorecardSection("Risk hotspots",
                         f"{len(risk_map.categories)} risky categories",
                         "Top: " + (risk_map.categories[0].category
                                    if risk_map.categories else "none")),
        ScorecardSection("Policy coverage", active_pack or "no active pack",
                         "Install a policy pack to tighten governance."),
        ScorecardSection("Runtime coverage", f"{runtime_sessions} session(s)",
                         "Pre-action enforcement coverage."),
        ScorecardSection("Approval bottlenecks", f"{metrics.blocked} blocked",
                         "High blocks may indicate friction or real risk."),
        ScorecardSection("Security findings", f"{security_rate:.0%} of runs",
                         "Keep security packs on."),
        ScorecardSection("Cost & ROI",
                         f"${metrics.total_cost_usd:.2f} total",
                         "Cost per trusted result informs ROI."),
    )

    blockers: list[str] = []
    if evaluations < 10:
        blockers.append("Too few evaluations to be confident; run more.")
    if active_pack is None:
        blockers.append("No active policy pack; governance is permissive.")
    if runtime_sessions == 0:
        blockers.append("No runtime enforcement sessions recorded.")
    if security_rate > 0.2:
        blockers.append(f"High security finding rate ({security_rate:.0%}).")
    if block_rate > 0.3:
        blockers.append(f"High block rate ({block_rate:.0%}) suggests risky agent work.")

    actions: list[str] = []
    if active_pack is None:
        actions.append("Install a policy pack (`codetrials policy pack install ...`).")
    if runtime_sessions == 0:
        actions.append("Run agents through the runtime proxy in enforce mode.")
    actions.append("Enable required checks for agent PRs (`codetrials enforcement install`).")
    actions.append("Route risky approvals to CODEOWNERS (`codetrials approvals route`).")
    actions.append("Publish a Trust Index edition to benchmark agents.")

    return RolloutScorecard(
        window=window,
        score=score,
        band=_band(score),
        sections=sections,
        blockers=tuple(blockers[:5]),
        actions=tuple(actions[:5]),
    )


def scorecard_markdown(scorecard: RolloutScorecard) -> str:
    lines = [
        f"# Rollout scorecard ({scorecard.window})",
        "",
        f"## Readiness score: {scorecard.score}/100 — {scorecard.band}",
        "",
        "| Section | Value | Note |",
        "| --- | --- | --- |",
    ]
    for section in scorecard.sections:
        lines.append(f"| {section.name} | {section.value} | {section.note} |")
    lines += ["", "## Top blockers to safe scale", ""]
    lines += [f"- {b}" for b in scorecard.blockers] or ["- None — ready to scale."]
    lines += ["", "## Recommended actions", ""]
    lines += [f"- {a}" for a in scorecard.actions]
    lines.append("")
    return "\n".join(lines) + "\n"
