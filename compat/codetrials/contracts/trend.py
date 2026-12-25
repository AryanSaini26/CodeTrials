"""Trend engine and weekly digest (Trials 029-030).

Detects source-free trends over the result ledger (improved, degraded, newly_breached, recovered,
evidence_became_stale, evidence_restored) and renders a weekly digest. Buckets, counts, and hashes
only.
"""

from __future__ import annotations

from typing import cast

from codetrials.contracts.common import find_forbidden_keys, hash_obj

SCHEMA_VERSION = "1.0"

_STATUS_RANK: dict[str, int] = {
    "healthy": 0, "insufficient_evidence": 1, "at_risk": 2, "breached": 3, "expired": 3}


def build_trend(ledger: object, *, label: str = "local_demo") -> dict[str, object]:
    """Build a source-free trend summary from the result ledger."""
    entries = _entries(ledger)
    direction = "unchanged"
    categories: list[str] = []
    if len(entries) >= 2:
        prev, curr = entries[-2], entries[-1]
        prev_rank = _STATUS_RANK.get(str(prev.get("contract_status")), 1)
        curr_rank = _STATUS_RANK.get(str(curr.get("contract_status")), 1)
        if curr_rank < prev_rank:
            direction = "improved"
            categories.append("recovered" if str(prev.get("contract_status")) == "breached"
                              else "improved")
        elif curr_rank > prev_rank:
            direction = "degraded"
            categories.append("newly_breached" if str(curr.get("contract_status")) == "breached"
                              else "degraded")
        prev_ins = int(str(prev.get("insufficient_evidence_count", 0)))
        curr_ins = int(str(curr.get("insufficient_evidence_count", 0)))
        if curr_ins > prev_ins:
            categories.append("evidence_became_stale")
        elif curr_ins < prev_ins:
            categories.append("evidence_restored")
    elif len(entries) == 1:
        direction = "unchanged"
    trend: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": label,
        "run_count": len(entries),
        "direction": direction,
        "trend_categories": categories or (["unchanged"] if entries else []),
        "current_contract_status": (
            str(entries[-1].get("contract_status")) if entries else "insufficient_evidence"),
        "history_present": len(entries) >= 2,
        "reason_codes": ["CONTRACT_RUN_READY"],
        "limitations": ["trend_compares_source_free_status_buckets_only"],
    }
    trend["trend_hash"] = hash_obj({k: v for k, v in trend.items() if k != "trend_hash"})
    if find_forbidden_keys(trend):
        trend["reason_codes"] = ["CONTRACT_PRIVACY_VIOLATION"]
    return trend


def build_digest(run: object, trend: object, *, label: str = "local_demo") -> dict[str, object]:
    """Build a source-free weekly digest from the latest run and trend."""
    run_data = cast("dict[str, object]", run) if isinstance(run, dict) else {}
    trend_data = cast("dict[str, object]", trend) if isinstance(trend, dict) else {}
    digest: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": label,
        "period_bucket": "weekly",
        "contract_status": str(run_data.get("contract_status", "insufficient_evidence")),
        "breached_count": run_data.get("breached_count", 0),
        "at_risk_count": run_data.get("at_risk_count", 0),
        "insufficient_evidence_count": run_data.get("insufficient_evidence_count", 0),
        "trend_direction": str(trend_data.get("direction", "unchanged")),
        "trend_categories": trend_data.get("trend_categories", []),
        "reason_codes": ["CONTRACT_RUN_READY"],
        "limitations": ["digest_is_source_free_buckets_and_counts_only"],
    }
    digest["digest_hash"] = hash_obj({k: v for k, v in digest.items() if k != "digest_hash"})
    return digest


def _entries(ledger: object) -> list[dict[str, object]]:
    if isinstance(ledger, dict):
        raw = cast("dict[str, object]", ledger).get("entries", [])
        if isinstance(raw, list):
            return [cast("dict[str, object]", e) for e in cast("list[object]", raw)
                    if isinstance(e, dict)]
    return []
