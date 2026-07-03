"""Policy compliance analysis.

Measures whether AI-agent usage follows required governance policies: routing through the AgentOps
policy, shadow-only mode where required, human review for sensitive tasks, strict guardrails, and
release-assurance for release-sensitive work. Detects bypass and missing-guardrail events. Buckets
and reason codes only.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

from codetrials.rollout.common import make_id, rate_bucket, sum_runs
from codetrials.rollout.evidence import CollectedEvidence, EvidenceRow

_SENSITIVE_GUARDRAILS: frozenset[str] = frozenset({
    "human_required", "release_assurance_required", "incident_sensitive",
    "appsec_validation_required", "kernel_required",
})


def _bypass_events(rows: list[EvidenceRow]) -> list[dict[str, object]]:
    events: list[dict[str, object]] = []
    for row in rows:
        if not row.policy_gated:
            events.append({"type": "policy_bypass", "agent_category": row.agent_category,
                           "task_category": row.task_category,
                           "team_bucket": row.team_bucket})
        if row.sensitive and not row.human_review and not row.shadow_observed \
                and row.guardrail_profile not in _SENSITIVE_GUARDRAILS:
            events.append({"type": "missing_sensitive_guardrail",
                           "agent_category": row.agent_category,
                           "task_category": row.task_category,
                           "team_bucket": row.team_bucket})
    return events


@dataclass(frozen=True, slots=True)
class PolicyCompliance:
    compliance_id: str
    schema_version: str
    time_window: str
    compliance_rate_bucket: str
    policy_gated_rate_bucket: str
    sensitive_human_review_rate_bucket: str
    bypass_events: tuple[dict[str, object], ...]
    missing_guardrail_events: tuple[dict[str, object], ...]
    status: str
    reason_codes: tuple[str, ...]
    confidence: str
    limitations: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "compliance_id": self.compliance_id,
            "schema_version": self.schema_version,
            "time_window": self.time_window,
            "compliance_rate_bucket": self.compliance_rate_bucket,
            "policy_gated_rate_bucket": self.policy_gated_rate_bucket,
            "sensitive_human_review_rate_bucket": self.sensitive_human_review_rate_bucket,
            "bypass_events": list(self.bypass_events),
            "missing_guardrail_events": list(self.missing_guardrail_events),
            "status": self.status,
            "reason_codes": list(self.reason_codes),
            "confidence": self.confidence,
            "limitations": list(self.limitations),
        }


def analyze_policy_compliance(evidence: CollectedEvidence) -> PolicyCompliance:
    rows = list(evidence.rows)
    total_runs = sum_runs(rows)
    gated_runs = sum(r.run_count for r in rows if r.policy_gated)
    sensitive_rows = [r for r in rows if r.sensitive]
    sensitive_reviewed = sum(1 for r in sensitive_rows if r.human_review or r.shadow_observed)

    events = _bypass_events(rows)
    bypass = tuple(e for e in events if e.get("type") == "policy_bypass")
    missing = tuple(e for e in events if e.get("type") == "missing_sensitive_guardrail")

    reason_codes: set[str] = set()
    if bypass:
        reason_codes.add("POLICY_BYPASS_DETECTED")
    if missing:
        reason_codes.add("SENSITIVE_TASKS_WITHOUT_GUARDRAILS")

    compliant_runs = gated_runs
    compliance_bucket = rate_bucket(compliant_runs, total_runs)
    if not rows:
        status = "insufficient_policy_evidence"
    elif not events:
        status = "compliant"
    elif compliance_bucket == "high":
        status = "partially_compliant"
    else:
        status = "bypassed"

    return PolicyCompliance(
        compliance_id=make_id("ctcompliance", [r.to_dict() for r in rows]),
        schema_version="1.0",
        time_window=evidence.time_window,
        compliance_rate_bucket=compliance_bucket,
        policy_gated_rate_bucket=rate_bucket(gated_runs, total_runs),
        sensitive_human_review_rate_bucket=rate_bucket(
            sensitive_reviewed, len(sensitive_rows) or 1) if sensitive_rows else "none",
        bypass_events=bypass,
        missing_guardrail_events=missing,
        status=status,
        reason_codes=tuple(sorted(reason_codes)),
        confidence=evidence.confidence,
        limitations=(
            "Compliance is inferred from routing/guardrail evidence; absence of evidence is not "
            "proof of compliance.",
            "Bypass events are reported as buckets/categories, never with raw identifiers.",
        ),
    )


def explain_policy_compliance(compliance: PolicyCompliance) -> str:
    return (
        f"Policy compliance {compliance.compliance_id}: status {compliance.status}, rate "
        f"{compliance.compliance_rate_bucket}. Bypass events {len(compliance.bypass_events)}, "
        f"missing-guardrail events {len(compliance.missing_guardrail_events)}. Confidence "
        f"{compliance.confidence}."
    )


def policy_compliance_from_dict(raw: dict[str, object]) -> PolicyCompliance:
    def _events(key: str) -> tuple[dict[str, object], ...]:
        value = raw.get(key, [])
        return tuple(cast("dict[str, object]", e) for e in cast("list[object]", value)
                     if isinstance(e, dict)) if isinstance(value, list) else ()

    return PolicyCompliance(
        compliance_id=str(raw.get("compliance_id", "")),
        schema_version=str(raw.get("schema_version", "1.0")),
        time_window=str(raw.get("time_window", "90d")),
        compliance_rate_bucket=str(raw.get("compliance_rate_bucket", "unknown")),
        policy_gated_rate_bucket=str(raw.get("policy_gated_rate_bucket", "unknown")),
        sensitive_human_review_rate_bucket=str(
            raw.get("sensitive_human_review_rate_bucket", "none")),
        bypass_events=_events("bypass_events"),
        missing_guardrail_events=_events("missing_guardrail_events"),
        status=str(raw.get("status", "insufficient_policy_evidence")),
        reason_codes=tuple(str(x) for x in cast("list[object]", raw.get("reason_codes", []))),
        confidence=str(raw.get("confidence", "low")),
        limitations=tuple(str(x) for x in cast("list[object]", raw.get("limitations", []))),
    )


def policy_compliance_report_html(compliance: PolicyCompliance) -> str:
    import html

    def event_rows(events: tuple[dict[str, object], ...]) -> str:
        return "".join(
            f"<tr><td>{html.escape(str(e.get('type')))}</td>"
            f"<td>{html.escape(str(e.get('agent_category')))}</td>"
            f"<td>{html.escape(str(e.get('task_category')))}</td></tr>"
            for e in events
        ) or "<tr><td colspan='3'>none</td></tr>"

    limits = "".join(f"<li>{html.escape(x)}</li>" for x in compliance.limitations)
    all_events = compliance.bypass_events + compliance.missing_guardrail_events
    return (
        "<!doctype html><html><head><meta charset='utf-8'><title>Policy compliance</title>"
        "</head><body><h1>Policy compliance</h1>"
        f"<p>Status: <strong>{html.escape(compliance.status)}</strong> · Rate: "
        f"<strong>{html.escape(compliance.compliance_rate_bucket)}</strong></p>"
        "<h2>Events</h2><table border='1' cellpadding='6'><tr><th>Type</th><th>Agent</th>"
        f"<th>Category</th></tr>{event_rows(all_events)}</table>"
        f"<h2>Limitations</h2><ul>{limits}</ul>"
        "<p><em>Buckets and categories only. No raw identifiers.</em></p>"
        "</body></html>\n"
    )
