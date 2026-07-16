"""Exceptions, remediation commitments, and escalation (Trials 033-036).

Turns objective results into accountable follow-through without changing any customer system
automatically. Exceptions and remediation commitments are source-free (categories, buckets, dates,
and hashes only — no names or free-form notes). The escalation evaluator recommends a category; it
never performs a live ticket or policy action.
"""

from __future__ import annotations

from typing import cast

from codetrials.contracts.common import find_forbidden_keys, hash_obj
from codetrials.contracts.reasons import (
    APPROVAL_CATEGORIES,
    ESCALATIONS,
    REMEDIATION_STATUSES,
    RISK_ACCEPTANCE_BUCKETS,
)

SCHEMA_VERSION = "1.0"


def build_exception(
    *,
    objective_category: str,
    reason_category: str = "risk_accepted",
    risk_acceptance_bucket: str = "medium",
    created_date: str = "2026-08-01",
    expiry_date: str = "2026-11-01",
    review_frequency: str = "monthly",
    approval_category: str = "jointly_approved",
    evidence_hashes: list[str] | None = None,
    label: str = "local_demo",
) -> dict[str, object]:
    """Build a source-free exception record (no names or free-form notes)."""
    risk_acceptance_bucket = (
        risk_acceptance_bucket if risk_acceptance_bucket in RISK_ACCEPTANCE_BUCKETS else "unknown")
    approval_category = (
        approval_category if approval_category in APPROVAL_CATEGORIES else "draft")
    exception: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": label,
        "objective_category": objective_category,
        "reason_category": reason_category,
        "risk_acceptance_bucket": risk_acceptance_bucket,
        "created_date": created_date,
        "expiry_date": expiry_date,
        "review_frequency": review_frequency,
        "approval_category": approval_category,
        "evidence_hashes": [h for h in (evidence_hashes or []) if h],
        "reason_codes": ["CONTRACT_EXCEPTION_ACTIVE"],
        "limitations": ["exception_records_categories_and_dates_not_free_form_notes"],
    }
    exception["exception_hash"] = hash_obj(
        {k: v for k, v in exception.items() if k != "exception_hash"})
    return exception


def expire_exceptions(exceptions: object, *, as_of_date: str) -> dict[str, object]:
    """Return a source-free view marking exceptions expired past ``as_of_date``."""
    items = _list(exceptions, "exceptions")
    active: list[dict[str, object]] = []
    expired: list[dict[str, object]] = []
    for exception in items:
        if str(exception.get("expiry_date", "9999-12-31")) < as_of_date:
            expired.append(exception)
        else:
            active.append(exception)
    result: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": "local_demo",
        "active_count": len(active),
        "expired_count": len(expired),
        "active_categories": [str(e.get("objective_category")) for e in active],
        "expired_categories": [str(e.get("objective_category")) for e in expired],
        "reason_codes": (
            ["CONTRACT_EXCEPTION_ACTIVE"] if not expired else ["CONTRACT_REMEDIATION_OVERDUE"]),
    }
    result["exceptions_state_hash"] = hash_obj(
        {k: v for k, v in result.items() if k != "exceptions_state_hash"})
    return result


def build_remediation_plan(run: object, *, label: str = "local_demo") -> dict[str, object]:
    """Build a source-free remediation plan from the objectives requiring remediation."""
    items: list[dict[str, object]] = []
    for result in _list(run, "objective_results"):
        if not result.get("remediation_required"):
            continue
        items.append({
            "objective_id": str(result.get("objective_id", "unknown")),
            "category": str(result.get("category", "unknown")),
            "severity_bucket": str(result.get("severity_bucket", "unknown")),
            "status": "planned",
        })
    plan: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": label,
        "commitment_count": len(items),
        "commitments": items,
        "reason_codes": ["CONTRACT_REMEDIATION_OVERDUE" if items else "CONTRACT_OBJECTIVE_MET"],
        "limitations": [
            "remediation_records_commitments_no_live_action_is_performed",
        ],
    }
    plan["remediation_state_hash"] = hash_obj(
        {k: v for k, v in plan.items() if k != "remediation_state_hash"})
    if find_forbidden_keys(plan):
        plan["reason_codes"] = ["CONTRACT_PRIVACY_VIOLATION"]
    return plan


def remediation_status(plan: object) -> dict[str, object]:
    """Summarize remediation commitments by status bucket."""
    counts: dict[str, int] = {s: 0 for s in REMEDIATION_STATUSES}
    for commitment in _list(plan, "commitments"):
        status = str(commitment.get("status", "planned"))
        if status in counts:
            counts[status] += 1
    total = sum(counts.values())
    return {
        "schema_version": SCHEMA_VERSION,
        "label": "local_demo",
        "commitment_count": total,
        "status_counts": counts,
        "overdue_count": counts["overdue"],
        "reason_codes": (
            ["CONTRACT_REMEDIATION_OVERDUE"] if counts["overdue"] else ["CONTRACT_OBJECTIVE_MET"]),
    }


def evaluate_escalation(run: object, remediation: object = None) -> dict[str, object]:
    """Recommend a source-free escalation category. Never performs a live action."""
    run_data = cast("dict[str, object]", run) if isinstance(run, dict) else {}
    breached = int(str(run_data.get("breached_count", 0)))
    at_risk = int(str(run_data.get("at_risk_count", 0)))
    insufficient = int(str(run_data.get("insufficient_evidence_count", 0)))
    overdue = 0
    if isinstance(remediation, dict):
        overdue = int(str(cast("dict[str, object]", remediation).get("overdue_count", 0)))

    if overdue > 0 or breached >= 3:
        recommendation = "executive_attention"
    elif breached > 0:
        recommendation = "remediation_due"
    elif insufficient >= 3:
        recommendation = "scope_reassessment"
    elif at_risk > 0:
        recommendation = "review"
    else:
        recommendation = "no_action"
    recommendation = recommendation if recommendation in ESCALATIONS else "review"
    return {
        "schema_version": SCHEMA_VERSION,
        "label": "local_demo",
        "recommendation": recommendation,
        "breached_count": breached,
        "at_risk_count": at_risk,
        "overdue_count": overdue,
        "reason_codes": ["CONTRACT_RUN_READY"],
        "limitations": ["escalation_recommends_a_category_no_live_action_is_performed"],
    }


def _list(payload: object, key: str) -> list[dict[str, object]]:
    if isinstance(payload, dict):
        items = cast("dict[str, object]", payload).get(key, [])
        if isinstance(items, list):
            return [cast("dict[str, object]", i) for i in cast("list[object]", items)
                    if isinstance(i, dict)]
    return []
