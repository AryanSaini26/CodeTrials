"""Agent portfolio optimizer.

Recommends, per (agent category, task category), whether to expand, restrict, keep limited, pause,
or gather more evidence — from local trust/risk/cost/value evidence. Each recommendation carries a
confidence bucket, reason codes, and evidence hashes. Never claims an agent is best globally.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import cast

from codetrials.rollout.common import group_by_pair, make_id, sum_runs
from codetrials.rollout.cost import dominant_cost_bucket
from codetrials.rollout.evidence import CollectedEvidence, EvidenceRow
from codetrials.rollout.risk import risk_bucket_for

_MIN_EVIDENCE = 4


def _row_hash(rows: list[EvidenceRow]) -> str:
    return hashlib.sha256(
        json.dumps([r.to_dict() for r in rows], sort_keys=True,
                   separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def _value_bucket(rows: list[EvidenceRow]) -> str:
    runs = sum_runs(rows)
    success = sum(r.success_count for r in rows)
    if runs == 0:
        return "unknown"
    ratio = success / runs
    if ratio >= 0.75:
        return "high"
    if ratio >= 0.4:
        return "medium"
    return "low"


def _decide(
    rows: list[EvidenceRow]
) -> tuple[str, str, tuple[str, ...]]:
    runs = sum_runs(rows)
    sensitive = any(r.sensitive for r in rows)
    incident = any(r.incident_linked for r in rows)
    trust_levels = {r.trust_level for r in rows}
    risk = risk_bucket_for(rows)
    cost = dominant_cost_bucket(rows)
    value = _value_bucket(rows)
    reason_codes: list[str] = []

    # Incident linkage and high-risk sensitive pairs pause regardless of trust evidence: an
    # incident is strong negative evidence that overrides a thin sample.
    if incident or (sensitive and risk in {"high", "critical"}):
        if incident:
            reason_codes.append("INCIDENT_LINKED_TO_AGENT_ROLLOUT")
        reason_codes.append("HIGH_RISK_AGENT_CATEGORY")
        confidence = "high" if runs >= 8 else "medium"
        return "pause_agent_rollout", confidence, tuple(reason_codes)

    if runs < _MIN_EVIDENCE or trust_levels == {"trust_insufficient_evidence"}:
        reason_codes.append("INSUFFICIENT_ROLLOUT_EVIDENCE")
        return "needs_more_evidence", "low", tuple(reason_codes)

    if sensitive and risk in {"medium"}:
        reason_codes.append("SENSITIVE_TASKS_WITHOUT_GUARDRAILS")
        return "keep_agent_limited", "medium", tuple(reason_codes)

    if cost == "high" and value in {"low", "medium"}:
        reason_codes.append("HIGH_COST_LOW_VALUE")
        return "restrict_agent", "medium", tuple(reason_codes)

    if risk in {"low"} and value == "high" and "trust_high" in trust_levels:
        reason_codes.append("HIGH_ADOPTION_HIGH_VALUE")
        confidence = "high" if runs >= 8 else "medium"
        return "expand_agent", confidence, tuple(reason_codes)

    return "keep_agent_limited", "medium" if runs >= 8 else "low", tuple(reason_codes)


@dataclass(frozen=True, slots=True)
class PortfolioRecommendation:
    agent_category: str
    task_category: str
    decision: str
    confidence: str
    reason_codes: tuple[str, ...]
    evidence_hashes: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "agent_category": self.agent_category,
            "task_category": self.task_category,
            "decision": self.decision,
            "confidence": self.confidence,
            "reason_codes": list(self.reason_codes),
            "evidence_hashes": list(self.evidence_hashes),
        }


@dataclass(frozen=True, slots=True)
class Portfolio:
    portfolio_id: str
    schema_version: str
    recommendations: tuple[PortfolioRecommendation, ...]
    confidence: str
    limitations: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "portfolio_id": self.portfolio_id,
            "schema_version": self.schema_version,
            "recommendations": [r.to_dict() for r in self.recommendations],
            "confidence": self.confidence,
            "limitations": list(self.limitations),
        }


def _overlap_reason(
    recommendations: list[PortfolioRecommendation],
) -> list[PortfolioRecommendation]:
    """Flag portfolio overlap: multiple expandable agents for the same task category."""
    by_category: dict[str, list[PortfolioRecommendation]] = {}
    for rec in recommendations:
        by_category.setdefault(rec.task_category, []).append(rec)
    updated: list[PortfolioRecommendation] = []
    for rec in recommendations:
        peers = by_category.get(rec.task_category, [])
        expandable = [p for p in peers if p.decision in {"expand_agent", "keep_agent_limited"}]
        if len(expandable) > 1 and rec.decision == "keep_agent_limited" \
                and "AGENT_PORTFOLIO_OVERLAP" not in rec.reason_codes:
            updated.append(PortfolioRecommendation(
                agent_category=rec.agent_category,
                task_category=rec.task_category,
                decision="restrict_agent",
                confidence=rec.confidence,
                reason_codes=(*rec.reason_codes, "AGENT_PORTFOLIO_OVERLAP"),
                evidence_hashes=rec.evidence_hashes,
            ))
        else:
            updated.append(rec)
    return updated


def recommend_portfolio(evidence: CollectedEvidence) -> Portfolio:
    recommendations: list[PortfolioRecommendation] = []
    for (agent, category), rows in sorted(group_by_pair(evidence.rows).items()):
        decision, confidence, reason_codes = _decide(rows)
        recommendations.append(PortfolioRecommendation(
            agent_category=agent,
            task_category=category,
            decision=decision,
            confidence=confidence,
            reason_codes=reason_codes,
            evidence_hashes=(_row_hash(rows),),
        ))
    recommendations = _overlap_reason(recommendations)
    return Portfolio(
        portfolio_id=make_id("ctportfolio", [r.to_dict() for r in recommendations]),
        schema_version="1.0",
        recommendations=tuple(recommendations),
        confidence=evidence.confidence,
        limitations=(
            "Recommendations are local and evidence-bounded; no agent is claimed best globally.",
            "Low-evidence pairs are reported as needs-more-evidence rather than guessed.",
        ),
    )


def explain_portfolio(portfolio: Portfolio) -> str:
    counts: dict[str, int] = {}
    for rec in portfolio.recommendations:
        counts[rec.decision] = counts.get(rec.decision, 0) + 1
    summary = ", ".join(f"{k}:{v}" for k, v in sorted(counts.items()))
    return (
        f"Portfolio {portfolio.portfolio_id}: {len(portfolio.recommendations)} agent/task pairs. "
        f"Decisions — {summary}. Confidence {portfolio.confidence}."
    )


def portfolio_from_dict(raw: dict[str, object]) -> Portfolio:
    recs: list[PortfolioRecommendation] = []
    for r in cast("list[object]", raw.get("recommendations", [])):
        if not isinstance(r, dict):
            continue
        rd = cast("dict[str, object]", r)
        recs.append(PortfolioRecommendation(
            agent_category=str(rd.get("agent_category", "")),
            task_category=str(rd.get("task_category", "")),
            decision=str(rd.get("decision", "needs_more_evidence")),
            confidence=str(rd.get("confidence", "low")),
            reason_codes=tuple(str(x) for x in cast("list[object]", rd.get("reason_codes", []))),
            evidence_hashes=tuple(str(x) for x in cast("list[object]",
                                                       rd.get("evidence_hashes", []))),
        ))
    return Portfolio(
        portfolio_id=str(raw.get("portfolio_id", "")),
        schema_version=str(raw.get("schema_version", "1.0")),
        recommendations=tuple(recs),
        confidence=str(raw.get("confidence", "low")),
        limitations=tuple(str(x) for x in cast("list[object]", raw.get("limitations", []))),
    )


def portfolio_report_html(portfolio: Portfolio) -> str:
    import html

    rows = "".join(
        f"<tr><td>{html.escape(r.agent_category)}</td><td>{html.escape(r.task_category)}</td>"
        f"<td>{html.escape(r.decision)}</td><td>{html.escape(r.confidence)}</td>"
        f"<td>{html.escape(', '.join(r.reason_codes) or 'none')}</td></tr>"
        for r in portfolio.recommendations
    ) or "<tr><td colspan='5'>No recommendations</td></tr>"
    limits = "".join(f"<li>{html.escape(x)}</li>" for x in portfolio.limitations)
    return (
        "<!doctype html><html><head><meta charset='utf-8'><title>Portfolio</title></head><body>"
        "<h1>Agent portfolio recommendation</h1>"
        "<table border='1' cellpadding='6'><tr><th>Agent</th><th>Category</th><th>Decision</th>"
        f"<th>Confidence</th><th>Reason codes</th></tr>{rows}</table>"
        f"<h2>Limitations</h2><ul>{limits}</ul>"
        "<p><em>Local, evidence-bounded recommendations. No global ranking.</em></p>"
        "</body></html>\n"
    )
