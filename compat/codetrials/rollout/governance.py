"""Governance gap detector.

Detects gaps in rollout controls (missing routing policy, budget limit, sensitive-task guardrails,
shadow mode, release assurance, incident feedback, human-review policy, agent registry, cost
attribution, unknown-agent detection, policy-update loop). Each gap has a severity, affected scope
bucket, and recommended action. Buckets and reason codes only.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import cast

from codetrials.rollout.common import make_id
from codetrials.rollout.evidence import CollectedEvidence
from codetrials.rollout.reasons import GOVERNANCE_GAP_CATEGORIES

_SEVERITY: dict[str, str] = {
    "missing_routing_policy": "high",
    "missing_budget_limit": "medium",
    "missing_sensitive_task_guardrails": "critical",
    "missing_shadow_mode": "medium",
    "missing_release_assurance": "high",
    "missing_incident_feedback": "medium",
    "missing_human_review_policy": "high",
    "missing_agent_registry": "medium",
    "missing_cost_attribution": "medium",
    "missing_unknown_agent_detection": "medium",
    "missing_policy_update_loop": "low",
}
_ACTION: dict[str, str] = {
    "missing_routing_policy": "add_policy_rule",
    "missing_budget_limit": "require_budget_approval",
    "missing_sensitive_task_guardrails": "require_strict_guardrails",
    "missing_shadow_mode": "require_shadow_mode",
    "missing_release_assurance": "require_strict_guardrails",
    "missing_incident_feedback": "increase_monitoring",
    "missing_human_review_policy": "require_human_review",
    "missing_agent_registry": "collect_more_evidence",
    "missing_cost_attribution": "require_budget_approval",
    "missing_unknown_agent_detection": "increase_monitoring",
    "missing_policy_update_loop": "add_policy_rule",
}


@dataclass(frozen=True, slots=True)
class GovernanceGap:
    category: str
    severity: str
    affected_scope_bucket: str
    recommended_action: str

    def to_dict(self) -> dict[str, object]:
        return {
            "category": self.category,
            "severity": self.severity,
            "affected_scope_bucket": self.affected_scope_bucket,
            "recommended_action": self.recommended_action,
        }


@dataclass(frozen=True, slots=True)
class GovernanceGaps:
    gaps_id: str
    schema_version: str
    gaps: tuple[GovernanceGap, ...]
    gap_count_bucket: str
    confidence: str

    def to_dict(self) -> dict[str, object]:
        return {
            "gaps_id": self.gaps_id,
            "schema_version": self.schema_version,
            "gaps": [g.to_dict() for g in self.gaps],
            "gap_count_bucket": self.gap_count_bucket,
            "confidence": self.confidence,
        }


def _gap(category: str, scope: str) -> GovernanceGap:
    return GovernanceGap(
        category=category,
        severity=_SEVERITY.get(category, "medium"),
        affected_scope_bucket=scope,
        recommended_action=_ACTION.get(category, "collect_more_evidence"),
    )


def detect_governance_gaps(
    evidence: CollectedEvidence, repo_root: Path | None = None
) -> GovernanceGaps:
    from codetrials.rollout.store import load_latest

    rows = list(evidence.rows)
    gaps: list[GovernanceGap] = []

    def _present(name: str) -> bool:
        if repo_root is None:
            return False
        return load_latest(repo_root, name) is not None

    def _agentops_routing_present() -> bool:
        if repo_root is None:
            return False
        from codetrials.agentops.store import load_latest as ao_load
        return ao_load(repo_root, "routing-policy.yaml") is not None

    if not _agentops_routing_present():
        gaps.append(_gap("missing_routing_policy", "org"))
    if not _present("finops-evaluation.json"):
        gaps.append(_gap("missing_budget_limit", "org"))
    if any(r.sensitive and not r.human_review and not r.shadow_observed
           and r.guardrail_profile == "standard" for r in rows):
        gaps.append(_gap("missing_sensitive_task_guardrails", "sensitive_domains"))
    if not any(r.shadow_observed for r in rows):
        gaps.append(_gap("missing_shadow_mode", "org"))
    if any(r.release_regression for r in rows) and not any(
            r.guardrail_profile == "release_assurance_required" for r in rows):
        gaps.append(_gap("missing_release_assurance", "release_sensitive"))
    if any(r.incident_linked for r in rows) and not _present("risk-analysis.json"):
        gaps.append(_gap("missing_incident_feedback", "org"))
    if any(r.sensitive for r in rows) and not any(r.human_review for r in rows):
        gaps.append(_gap("missing_human_review_policy", "sensitive_domains"))
    if not _present("agent-census.json"):
        gaps.append(_gap("missing_agent_registry", "org"))
    if all(r.cost_bucket == "unknown" for r in rows) and rows:
        gaps.append(_gap("missing_cost_attribution", "org"))
    if any(r.agent_category == "unknown" and r.run_count for r in rows):
        gaps.append(_gap("missing_unknown_agent_detection", "org"))
    if not _present("policy-update-plan.json"):
        gaps.append(_gap("missing_policy_update_loop", "org"))

    n = len(gaps)
    bucket = "none" if n == 0 else "low" if n <= 3 else "medium" if n <= 7 else "high"
    return GovernanceGaps(
        gaps_id=make_id("ctgaps", [g.to_dict() for g in gaps]),
        schema_version="1.0",
        gaps=tuple(gaps),
        gap_count_bucket=bucket,
        confidence=evidence.confidence,
    )


def all_gap_categories() -> tuple[str, ...]:
    return GOVERNANCE_GAP_CATEGORIES


def explain_governance_gaps(gaps: GovernanceGaps) -> str:
    critical = [g.category for g in gaps.gaps if g.severity == "critical"]
    return (
        f"Governance gaps {gaps.gaps_id}: {len(gaps.gaps)} gaps ({gaps.gap_count_bucket}). "
        f"Critical: {', '.join(critical) or 'none'}. Confidence {gaps.confidence}."
    )


def governance_gaps_from_dict(raw: dict[str, object]) -> GovernanceGaps:
    gaps: list[GovernanceGap] = []
    for g in cast("list[object]", raw.get("gaps", [])):
        if not isinstance(g, dict):
            continue
        gd = cast("dict[str, object]", g)
        gaps.append(GovernanceGap(
            category=str(gd.get("category", "")),
            severity=str(gd.get("severity", "medium")),
            affected_scope_bucket=str(gd.get("affected_scope_bucket", "org")),
            recommended_action=str(gd.get("recommended_action", "collect_more_evidence")),
        ))
    return GovernanceGaps(
        gaps_id=str(raw.get("gaps_id", "")),
        schema_version=str(raw.get("schema_version", "1.0")),
        gaps=tuple(gaps),
        gap_count_bucket=str(raw.get("gap_count_bucket", "none")),
        confidence=str(raw.get("confidence", "low")),
    )


def governance_gaps_report_html(gaps: GovernanceGaps) -> str:
    import html

    rows = "".join(
        f"<tr><td>{html.escape(g.category)}</td><td>{html.escape(g.severity)}</td>"
        f"<td>{html.escape(g.affected_scope_bucket)}</td>"
        f"<td>{html.escape(g.recommended_action)}</td></tr>"
        for g in gaps.gaps
    ) or "<tr><td colspan='4'>No gaps detected</td></tr>"
    return (
        "<!doctype html><html><head><meta charset='utf-8'><title>Governance gaps</title>"
        "</head><body><h1>Governance gaps</h1>"
        f"<p>Gap count: <strong>{html.escape(gaps.gap_count_bucket)}</strong></p>"
        "<table border='1' cellpadding='6'><tr><th>Category</th><th>Severity</th>"
        f"<th>Scope</th><th>Recommended action</th></tr>{rows}</table>"
        "<p><em>Aggregate governance gaps. No private data.</em></p>"
        "</body></html>\n"
    )
