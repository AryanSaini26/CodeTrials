"""Review burden analysis.

Measures the downstream human review burden caused by AI-agent work, by agent, task category, and
sensitive domain. Buckets only; no raw churn counts, file paths, or review text.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

from codetrials.rollout.common import group_by_agent, group_by_category, make_id, sum_runs
from codetrials.rollout.evidence import CollectedEvidence, EvidenceRow

# Risk/burden signals that add to review burden when present in evidence.
_BURDEN_SIGNALS: frozenset[str] = frozenset({
    "outside_scope_file_churn", "patch_size_growth", "repeated_test_failures",
    "test_skip_added", "test_deletion", "ci_file_touched", "dependency_churn",
    "assertion_weakening",
})
_RANK = {"none": 0, "unknown": 0, "low": 1, "medium": 2, "high": 3}
_BY_RANK = {0: "low", 1: "low", 2: "medium", 3: "high"}


def _burden_for(rows: list[EvidenceRow]) -> str:
    weighted = 0
    weight = 0
    signal_pressure = 0
    for row in rows:
        rank = _RANK.get(row.review_burden_bucket, 0)
        weighted += rank * max(row.run_count, 1)
        weight += max(row.run_count, 1)
        signal_pressure += sum(
            count for signal, count in row.risk_signal_counts.items()
            if signal in _BURDEN_SIGNALS)
    if weight == 0:
        return "unknown"
    avg = weighted / weight
    if signal_pressure >= 3:
        avg += 1
    return _BY_RANK.get(min(3, round(avg)), "medium")


def _grouped_burden(groups: dict[str, list[EvidenceRow]]) -> dict[str, str]:
    return {key: _burden_for(group) for key, group in sorted(groups.items())}


@dataclass(frozen=True, slots=True)
class ReviewBurdenAnalysis:
    review_burden_id: str
    schema_version: str
    time_window: str
    overall_burden_bucket: str
    burden_by_agent: dict[str, str]
    burden_by_task_category: dict[str, str]
    burden_by_sensitive_domain: dict[str, str]
    manual_approval_required_bucket: str
    confidence: str
    limitations: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "review_burden_id": self.review_burden_id,
            "schema_version": self.schema_version,
            "time_window": self.time_window,
            "overall_burden_bucket": self.overall_burden_bucket,
            "burden_by_agent": self.burden_by_agent,
            "burden_by_task_category": self.burden_by_task_category,
            "burden_by_sensitive_domain": self.burden_by_sensitive_domain,
            "manual_approval_required_bucket": self.manual_approval_required_bucket,
            "confidence": self.confidence,
            "limitations": list(self.limitations),
        }


def analyze_review_burden(evidence: CollectedEvidence) -> ReviewBurdenAnalysis:
    rows = list(evidence.rows)
    sensitive_groups: dict[str, list[EvidenceRow]] = {}
    for row in rows:
        if row.sensitive:
            sensitive_groups.setdefault(row.task_category, []).append(row)
    manual = sum(r.run_count for r in rows if r.human_review)
    total = sum_runs(rows)

    return ReviewBurdenAnalysis(
        review_burden_id=make_id("ctreview", [r.to_dict() for r in rows]),
        schema_version="1.0",
        time_window=evidence.time_window,
        overall_burden_bucket=_burden_for(rows),
        burden_by_agent=_grouped_burden(group_by_agent(rows)),
        burden_by_task_category=_grouped_burden(group_by_category(rows)),
        burden_by_sensitive_domain=_grouped_burden(sensitive_groups),
        manual_approval_required_bucket=(
            "high" if total and manual / max(len(rows), 1) >= 0.5 else
            "medium" if manual else "low"),
        confidence=evidence.confidence,
        limitations=(
            "Review burden combines review-burden buckets and risk signals; it is a proxy.",
            "No file paths, churn counts, or review text are exposed.",
        ),
    )


def explain_review_burden(analysis: ReviewBurdenAnalysis) -> str:
    return (
        f"Review burden {analysis.review_burden_id}: overall "
        f"{analysis.overall_burden_bucket}. Sensitive domains "
        f"{len(analysis.burden_by_sensitive_domain)}; manual approval "
        f"{analysis.manual_approval_required_bucket}. Confidence {analysis.confidence}."
    )


def review_burden_from_dict(raw: dict[str, object]) -> ReviewBurdenAnalysis:
    def _sd(key: str) -> dict[str, str]:
        value = raw.get(key, {})
        return {str(k): str(v) for k, v in cast("dict[str, object]", value).items()} \
            if isinstance(value, dict) else {}

    return ReviewBurdenAnalysis(
        review_burden_id=str(raw.get("review_burden_id", "")),
        schema_version=str(raw.get("schema_version", "1.0")),
        time_window=str(raw.get("time_window", "90d")),
        overall_burden_bucket=str(raw.get("overall_burden_bucket", "unknown")),
        burden_by_agent=_sd("burden_by_agent"),
        burden_by_task_category=_sd("burden_by_task_category"),
        burden_by_sensitive_domain=_sd("burden_by_sensitive_domain"),
        manual_approval_required_bucket=str(raw.get("manual_approval_required_bucket", "low")),
        confidence=str(raw.get("confidence", "low")),
        limitations=tuple(str(x) for x in cast("list[object]", raw.get("limitations", []))),
    )


def review_burden_report_html(analysis: ReviewBurdenAnalysis) -> str:
    import html

    def table(mapping: dict[str, str], header: str) -> str:
        rows = "".join(
            f"<tr><td>{html.escape(k)}</td><td>{html.escape(v)}</td></tr>"
            for k, v in mapping.items()
        ) or "<tr><td colspan='2'>none</td></tr>"
        return ("<table border='1' cellpadding='6'>"
                f"<tr><th>{html.escape(header)}</th><th>Burden</th></tr>{rows}</table>")

    limits = "".join(f"<li>{html.escape(x)}</li>" for x in analysis.limitations)
    return (
        "<!doctype html><html><head><meta charset='utf-8'><title>Review burden</title>"
        "</head><body><h1>Review burden</h1>"
        f"<p>Overall: <strong>{html.escape(analysis.overall_burden_bucket)}</strong> · "
        f"Confidence: <strong>{html.escape(analysis.confidence)}</strong></p>"
        f"<h2>By agent</h2>{table(analysis.burden_by_agent, 'Agent')}"
        f"<h2>By task category</h2>{table(analysis.burden_by_task_category, 'Category')}"
        f"<h2>By sensitive domain</h2>{table(analysis.burden_by_sensitive_domain, 'Domain')}"
        f"<h2>Limitations</h2><ul>{limits}</ul>"
        "<p><em>Proxy buckets only. No churn counts or review text.</em></p>"
        "</body></html>\n"
    )
