"""Value proxy analysis.

Estimates value *without* making false productivity or ROI claims. Every metric is explicitly a
proxy expressed as a bucket. No exact ROI, no individual productivity metrics. Limitations are
always included.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

from codetrials.rollout.common import make_id, rate_bucket, sum_runs, sum_success
from codetrials.rollout.evidence import CollectedEvidence


def _attempts_per_success_bucket(runs: int, success: int) -> str:
    if success <= 0:
        return "unknown" if runs == 0 else "high"
    ratio = runs / success
    if ratio <= 1.3:
        return "low"
    if ratio <= 2.0:
        return "medium"
    return "high"


@dataclass(frozen=True, slots=True)
class ValueProxies:
    value_id: str
    schema_version: str
    time_window: str
    successful_task_rate: str
    policy_pass_rate: str
    safe_delegation_rate: str
    merged_pr_proxy: str
    time_to_pr_bucket: str
    attempts_per_success: str
    human_handoff_rate: str
    review_rework_rate: str
    release_success_proxy: str
    incident_free_release_proxy: str
    overall_value_bucket: str
    confidence: str
    limitations: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "value_id": self.value_id,
            "schema_version": self.schema_version,
            "time_window": self.time_window,
            "successful_task_rate": self.successful_task_rate,
            "policy_pass_rate": self.policy_pass_rate,
            "safe_delegation_rate": self.safe_delegation_rate,
            "merged_pr_proxy": self.merged_pr_proxy,
            "time_to_pr_bucket": self.time_to_pr_bucket,
            "attempts_per_success": self.attempts_per_success,
            "human_handoff_rate": self.human_handoff_rate,
            "review_rework_rate": self.review_rework_rate,
            "release_success_proxy": self.release_success_proxy,
            "incident_free_release_proxy": self.incident_free_release_proxy,
            "overall_value_bucket": self.overall_value_bucket,
            "confidence": self.confidence,
            "limitations": list(self.limitations),
        }


def _overall(success: str, safe: str, merged: str) -> str:
    order = {"unknown": 0, "low": 1, "medium": 2, "high": 3}
    values = [order.get(success, 0), order.get(safe, 0), order.get(merged, 0)]
    avg = sum(values) / len(values)
    if avg >= 2.3:
        return "high"
    if avg >= 1.3:
        return "medium"
    return "low"


def analyze_value(evidence: CollectedEvidence) -> ValueProxies:
    rows = list(evidence.rows)
    runs = sum_runs(rows)
    success = sum_success(rows)
    merged = sum(r.merged_pr_count for r in rows)
    handoffs = sum(1 for r in rows if r.human_review)
    review_high = sum(r.run_count for r in rows if r.review_burden_bucket == "high")
    policy_gated = sum(r.run_count for r in rows if r.policy_gated)
    safe_delegated = sum(r.run_count for r in rows
                         if not r.sensitive and r.success_count and not r.incident_linked)
    release_rows = [r for r in rows if r.merged_pr_count or r.release_regression]
    release_success = sum(1 for r in release_rows if not r.release_regression)
    incident_free = sum(r.run_count for r in rows if not r.incident_linked)

    success_rate = rate_bucket(success, runs)
    safe_rate = rate_bucket(safe_delegated, runs)
    merged_proxy = rate_bucket(merged, runs)

    return ValueProxies(
        value_id=make_id("ctvalue", [r.to_dict() for r in rows]),
        schema_version="1.0",
        time_window=evidence.time_window,
        successful_task_rate=success_rate,
        policy_pass_rate=rate_bucket(policy_gated, runs),
        safe_delegation_rate=safe_rate,
        merged_pr_proxy=merged_proxy,
        time_to_pr_bucket="unknown",
        attempts_per_success=_attempts_per_success_bucket(runs, success),
        human_handoff_rate=rate_bucket(handoffs, len(rows) or 1),
        review_rework_rate=rate_bucket(review_high, runs),
        release_success_proxy=rate_bucket(release_success, len(release_rows) or 1),
        incident_free_release_proxy=rate_bucket(incident_free, runs),
        overall_value_bucket=_overall(success_rate, safe_rate, merged_proxy),
        confidence=evidence.confidence,
        limitations=(
            "Every metric here is a proxy, not a measurement of productivity or ROI.",
            "Merged-PR and release proxies depend on available PR/release evidence.",
            "No individual productivity is computed; buckets are aggregate.",
        ),
    )


def explain_value(value: ValueProxies) -> str:
    return (
        f"Value {value.value_id} (proxies): overall {value.overall_value_bucket}. "
        f"Success-rate {value.successful_task_rate}, safe-delegation {value.safe_delegation_rate}, "
        f"merged-PR proxy {value.merged_pr_proxy}, handoff {value.human_handoff_rate}. "
        f"Confidence {value.confidence}."
    )


def value_from_dict(raw: dict[str, object]) -> ValueProxies:
    return ValueProxies(
        value_id=str(raw.get("value_id", "")),
        schema_version=str(raw.get("schema_version", "1.0")),
        time_window=str(raw.get("time_window", "90d")),
        successful_task_rate=str(raw.get("successful_task_rate", "unknown")),
        policy_pass_rate=str(raw.get("policy_pass_rate", "unknown")),
        safe_delegation_rate=str(raw.get("safe_delegation_rate", "unknown")),
        merged_pr_proxy=str(raw.get("merged_pr_proxy", "unknown")),
        time_to_pr_bucket=str(raw.get("time_to_pr_bucket", "unknown")),
        attempts_per_success=str(raw.get("attempts_per_success", "unknown")),
        human_handoff_rate=str(raw.get("human_handoff_rate", "unknown")),
        review_rework_rate=str(raw.get("review_rework_rate", "unknown")),
        release_success_proxy=str(raw.get("release_success_proxy", "unknown")),
        incident_free_release_proxy=str(raw.get("incident_free_release_proxy", "unknown")),
        overall_value_bucket=str(raw.get("overall_value_bucket", "low")),
        confidence=str(raw.get("confidence", "low")),
        limitations=tuple(str(x) for x in cast("list[object]", raw.get("limitations", []))),
    )


def value_report_html(value: ValueProxies) -> str:
    import html

    metrics = (
        ("Successful task rate", value.successful_task_rate),
        ("Policy pass rate", value.policy_pass_rate),
        ("Safe delegation rate", value.safe_delegation_rate),
        ("Merged PR proxy", value.merged_pr_proxy),
        ("Attempts per success", value.attempts_per_success),
        ("Human handoff rate", value.human_handoff_rate),
        ("Review rework rate", value.review_rework_rate),
        ("Release success proxy", value.release_success_proxy),
        ("Incident-free release proxy", value.incident_free_release_proxy),
    )
    rows = "".join(
        f"<tr><td>{html.escape(name)}</td><td>{html.escape(bucket)}</td></tr>"
        for name, bucket in metrics
    )
    limits = "".join(f"<li>{html.escape(x)}</li>" for x in value.limitations)
    return (
        "<!doctype html><html><head><meta charset='utf-8'><title>Value proxies</title>"
        "</head><body><h1>Value proxies</h1>"
        f"<p>Overall value: <strong>{html.escape(value.overall_value_bucket)}</strong> · "
        f"Confidence: <strong>{html.escape(value.confidence)}</strong></p>"
        "<table border='1' cellpadding='6'><tr><th>Proxy</th><th>Bucket</th></tr>"
        f"{rows}</table><h2>Limitations</h2><ul>{limits}</ul>"
        "<p><em>All metrics are proxies. Not a productivity or ROI measurement.</em></p>"
        "</body></html>\n"
    )
