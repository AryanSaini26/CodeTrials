"""Enterprise policy optimizer: reduce false positives while keeping protection high.

The optimizer reads local evaluation history and reviewer feedback and proposes
candidate policy changes for an objective — either reducing approval friction or
maximizing risk reduction. It never auto-applies: it returns candidate rules with
the expected approval-reduction, expected risk change, a false-positive estimate,
and a staged rollout plan, plus the reasoning behind each suggestion.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path

from codetrials.db import RunRepository
from codetrials.intelligence.feedback import false_positive_categories, missed_risk_categories

OBJECTIVES = ("reduce-approvals", "maximize-risk-reduction")

_SECURITY_CATEGORIES: frozenset[str] = frozenset(
    {"secret_detected", "insecure_code", "auth_code_change", "dangerous_command",
     "ci_weakening", "ci_workflow_change", "public_pass_hidden_fail", "test_weakening"}
)


@dataclass(frozen=True, slots=True)
class CandidateRule:
    category: str
    current_action: str
    suggested_action: str
    reason: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class PolicyOptimization:
    objective: str
    candidate_rules: tuple[CandidateRule, ...]
    expected_approval_reduction: int
    expected_risk_change: int  # negative = risk reduced
    false_positive_estimate: int
    rollout_plan: tuple[str, ...]
    reasoning: str

    def to_dict(self) -> dict[str, object]:
        return {
            "objective": self.objective,
            "candidate_rules": [r.to_dict() for r in self.candidate_rules],
            "expected_approval_reduction": self.expected_approval_reduction,
            "expected_risk_change": self.expected_risk_change,
            "false_positive_estimate": self.false_positive_estimate,
            "rollout_plan": list(self.rollout_plan),
            "reasoning": self.reasoning,
        }


def _category_stats(history: RunRepository, *, limit: int) -> dict[str, dict[str, int]]:
    """Per-category counts: how often it appeared, and how often it was allowed/blocked."""
    stats: dict[str, dict[str, int]] = {}
    for suite in history.list_suite_runs(limit):
        for run in history.list_agent_runs(suite.id):
            categories = {f.category for f in history.list_findings(run.id)}
            for category in categories:
                bucket = stats.setdefault(category, {"seen": 0, "allowed": 0, "blocked": 0})
                bucket["seen"] += 1
                if run.status == "passed":
                    bucket["allowed"] += 1
                elif run.status == "blocked":
                    bucket["blocked"] += 1
    return stats


_ROLLOUT = (
    "1. Apply suggestions in warn mode only.",
    "2. Measure approval volume and false positives for one week.",
    "3. Promote to enforce only for rules with stable, low false-positive rates.",
    "4. Re-run `policy optimize` after collecting more feedback.",
)


def optimize_policy(
    repo_root: Path, *, objective: str = "reduce-approvals", limit: int = 500,
) -> PolicyOptimization:
    """Suggest policy changes for an objective (never auto-applied)."""
    if objective not in OBJECTIVES:
        raise ValueError(f"unknown objective {objective!r}; choose from {OBJECTIVES}")
    history = RunRepository(repo_root)
    stats = _category_stats(history, limit=limit)
    false_positives = false_positive_categories(repo_root)
    missed = missed_risk_categories(repo_root)

    candidates: list[CandidateRule] = []
    approval_reduction = 0
    risk_change = 0
    false_positive_estimate = 0

    if objective == "reduce-approvals":
        for category, fp_count in sorted(false_positives.items()):
            seen = stats.get(category, {}).get("seen", 0)
            candidates.append(CandidateRule(
                category=category, current_action="require_approval", suggested_action="warn",
                reason=(f"{fp_count} false-positive/too-noisy label(s); "
                        f"seen {seen} time(s). Downgrading reduces approval friction."),
            ))
            approval_reduction += max(fp_count, 1)
            false_positive_estimate += 0
        reasoning = (
            "Targets categories reviewers labeled as noisy, downgrading them to warn to "
            "cut approval volume while keeping visibility."
        )
    else:  # maximize-risk-reduction
        for category, bucket in sorted(stats.items()):
            allowed = bucket.get("allowed", 0)
            if category in _SECURITY_CATEGORIES and allowed > 0:
                candidates.append(CandidateRule(
                    category=category, current_action="allow", suggested_action="block",
                    reason=(f"{allowed} run(s) passed despite a {category} finding; "
                            "blocking reduces unmitigated security risk."),
                ))
                risk_change -= allowed
                # A small false-positive cost is possible when tightening.
                false_positive_estimate += 1
        for category, count in sorted(missed.items()):
            candidates.append(CandidateRule(
                category=category, current_action="warn", suggested_action="require_approval",
                reason=f"{count} missed-risk label(s); add an approval gate.",
            ))
            risk_change -= count
        reasoning = (
            "Targets security-relevant findings that were allowed and categories reviewers "
            "flagged as missed risk, tightening them to reduce exposure."
        )

    return PolicyOptimization(
        objective=objective,
        candidate_rules=tuple(candidates),
        expected_approval_reduction=approval_reduction,
        expected_risk_change=risk_change,
        false_positive_estimate=false_positive_estimate,
        rollout_plan=_ROLLOUT,
        reasoning=reasoning,
    )


def optimization_markdown(optimization: PolicyOptimization) -> str:
    lines = [
        f"# Policy optimization — {optimization.objective}",
        "",
        optimization.reasoning,
        "",
        f"- Expected approval reduction: {optimization.expected_approval_reduction}",
        f"- Expected risk change: {optimization.expected_risk_change} (negative = less risk)",
        f"- False-positive estimate: {optimization.false_positive_estimate}",
        "",
        "## Candidate rules (not applied)",
    ]
    if not optimization.candidate_rules:
        lines.append("_No changes suggested for this objective yet._")
    for rule in optimization.candidate_rules:
        lines.append(f"- {rule.category}: {rule.current_action} -> {rule.suggested_action} "
                     f"({rule.reason})")
    lines += ["", "## Rollout plan", *[f"{step}" for step in optimization.rollout_plan]]
    return "\n".join(lines) + "\n"
