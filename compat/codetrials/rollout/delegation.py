"""Safe delegation matrix.

Produces a clear matrix of what can be delegated to agents: per task category / risk domain, the
recommended and fallback agent, an allowed autonomy level, required guardrails, whether human review
is required, a confidence bucket, and reason codes. Sensitive domains require strict controls;
unknown tasks route to shadow / collect-more-evidence.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

from codetrials.agentops.reasons import SENSITIVE_TASK_CATEGORIES
from codetrials.rollout.common import group_by_category, make_id, sum_runs
from codetrials.rollout.evidence import CollectedEvidence, EvidenceRow
from codetrials.rollout.reasons import SENSITIVE_GUARDRAIL_PROFILES
from codetrials.rollout.risk import risk_bucket_for

_AUTONOMY_LEVELS: tuple[str, ...] = (
    "autonomous", "supervised", "shadow_only", "human_required",
)


def _score_agent(rows: list[EvidenceRow]) -> float:
    runs = sum_runs(rows)
    if runs == 0:
        return -1.0
    success = sum(r.success_count for r in rows) / runs
    trust = max((3 if r.trust_level == "trust_high" else
                 2 if r.trust_level == "trust_medium" else
                 1 if r.trust_level == "trust_low" else 0) for r in rows)
    risk_penalty = {"critical": 3, "high": 2, "medium": 1}.get(risk_bucket_for(rows), 0)
    return success * 2 + trust - risk_penalty


@dataclass(frozen=True, slots=True)
class DelegationRow:
    task_category: str
    risk_domain: str
    recommended_agent: str
    fallback_agent: str
    allowed_autonomy_level: str
    required_guardrails: tuple[str, ...]
    human_review_required: bool
    confidence: str
    reason_codes: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "task_category": self.task_category,
            "risk_domain": self.risk_domain,
            "recommended_agent": self.recommended_agent,
            "fallback_agent": self.fallback_agent,
            "allowed_autonomy_level": self.allowed_autonomy_level,
            "required_guardrails": list(self.required_guardrails),
            "human_review_required": self.human_review_required,
            "confidence": self.confidence,
            "reason_codes": list(self.reason_codes),
        }


@dataclass(frozen=True, slots=True)
class DelegationMatrix:
    matrix_id: str
    schema_version: str
    rows: tuple[DelegationRow, ...]
    confidence: str
    limitations: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "matrix_id": self.matrix_id,
            "schema_version": self.schema_version,
            "rows": [r.to_dict() for r in self.rows],
            "confidence": self.confidence,
            "limitations": list(self.limitations),
        }


def _row_for(category: str, rows: list[EvidenceRow]) -> DelegationRow:
    sensitive = category in SENSITIVE_TASK_CATEGORIES or any(r.sensitive for r in rows)
    risk = risk_bucket_for(rows) if rows else "unknown"
    total_runs = sum_runs(rows)
    reason_codes: list[str] = []

    by_agent: dict[str, list[EvidenceRow]] = {}
    for row in rows:
        by_agent.setdefault(row.agent_category, []).append(row)
    ranked = sorted(by_agent.items(), key=lambda kv: _score_agent(kv[1]), reverse=True)
    ranked = [(agent, group) for agent, group in ranked if _score_agent(group) > 0]

    recommended = ranked[0][0] if ranked else "none"
    fallback = ranked[1][0] if len(ranked) > 1 else "human"

    if total_runs < 4 or not ranked:
        reason_codes.append("INSUFFICIENT_ROLLOUT_EVIDENCE")
        autonomy = "shadow_only" if not sensitive else "human_required"
        human_review = sensitive
        confidence = "low"
        guardrails: tuple[str, ...] = ("shadow_only",) if not sensitive \
            else SENSITIVE_GUARDRAIL_PROFILES
        recommended = recommended if ranked else "collect_more_evidence"
    elif sensitive or risk in {"high", "critical"}:
        reason_codes.append("HIGH_RISK_AGENT_CATEGORY" if risk in {"high", "critical"}
                            else "SENSITIVE_TASKS_WITHOUT_GUARDRAILS")
        autonomy = "human_required"
        human_review = True
        confidence = "medium"
        guardrails = SENSITIVE_GUARDRAIL_PROFILES
    elif risk == "medium":
        autonomy = "supervised"
        human_review = False
        confidence = "medium"
        guardrails = ("pr_firewall",)
    else:
        reason_codes.append("HIGH_ADOPTION_HIGH_VALUE")
        autonomy = "autonomous"
        human_review = False
        confidence = "high" if total_runs >= 8 else "medium"
        guardrails = ("standard",)

    risk_domain = "sensitive" if sensitive else ("elevated" if risk in {"high", "critical"}
                                                 else "standard")
    return DelegationRow(
        task_category=category,
        risk_domain=risk_domain,
        recommended_agent=recommended,
        fallback_agent=fallback,
        allowed_autonomy_level=autonomy,
        required_guardrails=guardrails,
        human_review_required=human_review,
        confidence=confidence,
        reason_codes=tuple(reason_codes),
    )


def build_delegation_matrix(evidence: CollectedEvidence) -> DelegationMatrix:
    rows = [_row_for(category, group)
            for category, group in sorted(group_by_category(evidence.rows).items())]
    return DelegationMatrix(
        matrix_id=make_id("ctdeleg", [r.to_dict() for r in rows]),
        schema_version="1.0",
        rows=tuple(rows),
        confidence=evidence.confidence,
        limitations=(
            "Delegation recommendations are local and evidence-bounded.",
            "Sensitive domains always require strict controls or human review.",
        ),
    )


def explain_delegation(matrix: DelegationMatrix) -> str:
    autonomous = [r.task_category for r in matrix.rows
                  if r.allowed_autonomy_level == "autonomous"]
    human = [r.task_category for r in matrix.rows if r.human_review_required]
    return (
        f"Delegation matrix {matrix.matrix_id}: {len(matrix.rows)} task categories. "
        f"Autonomous-eligible: {', '.join(autonomous) or 'none'}. Human-review-required: "
        f"{', '.join(human) or 'none'}. Confidence {matrix.confidence}."
    )


def delegation_from_dict(raw: dict[str, object]) -> DelegationMatrix:
    rows: list[DelegationRow] = []
    for r in cast("list[object]", raw.get("rows", [])):
        if not isinstance(r, dict):
            continue
        rd = cast("dict[str, object]", r)
        rows.append(DelegationRow(
            task_category=str(rd.get("task_category", "")),
            risk_domain=str(rd.get("risk_domain", "standard")),
            recommended_agent=str(rd.get("recommended_agent", "none")),
            fallback_agent=str(rd.get("fallback_agent", "human")),
            allowed_autonomy_level=str(rd.get("allowed_autonomy_level", "shadow_only")),
            required_guardrails=tuple(str(x) for x in cast("list[object]",
                                                           rd.get("required_guardrails", []))),
            human_review_required=bool(rd.get("human_review_required", True)),
            confidence=str(rd.get("confidence", "low")),
            reason_codes=tuple(str(x) for x in cast("list[object]", rd.get("reason_codes", []))),
        ))
    return DelegationMatrix(
        matrix_id=str(raw.get("matrix_id", "")),
        schema_version=str(raw.get("schema_version", "1.0")),
        rows=tuple(rows),
        confidence=str(raw.get("confidence", "low")),
        limitations=tuple(str(x) for x in cast("list[object]", raw.get("limitations", []))),
    )


def delegation_report_html(matrix: DelegationMatrix) -> str:
    import html

    rows = "".join(
        f"<tr><td>{html.escape(r.task_category)}</td><td>{html.escape(r.risk_domain)}</td>"
        f"<td>{html.escape(r.recommended_agent)}</td><td>{html.escape(r.fallback_agent)}</td>"
        f"<td>{html.escape(r.allowed_autonomy_level)}</td>"
        f"<td>{html.escape('yes' if r.human_review_required else 'no')}</td>"
        f"<td>{html.escape(r.confidence)}</td></tr>"
        for r in matrix.rows
    ) or "<tr><td colspan='7'>No delegation rows</td></tr>"
    limits = "".join(f"<li>{html.escape(x)}</li>" for x in matrix.limitations)
    return (
        "<!doctype html><html><head><meta charset='utf-8'><title>Delegation matrix</title>"
        "</head><body><h1>Safe delegation matrix</h1>"
        "<table border='1' cellpadding='6'><tr><th>Task</th><th>Risk domain</th>"
        "<th>Recommended</th><th>Fallback</th><th>Autonomy</th><th>Human review</th>"
        f"<th>Confidence</th></tr>{rows}</table>"
        f"<h2>Limitations</h2><ul>{limits}</ul>"
        "<p><em>Local, evidence-bounded delegation guidance.</em></p>"
        "</body></html>\n"
    )
