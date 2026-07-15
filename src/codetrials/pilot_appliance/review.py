"""Finding review workflow (Phase 13).

A lightweight, source-free review workflow over the collected findings. Review updates are dry-run
by default and confirm-gated. Reviews carry review-status buckets, note *categories*, owner
categories, and confidence buckets only — never raw notes or real identities.
"""

from __future__ import annotations

from typing import cast

from codetrials.pilot_appliance.common import find_forbidden_keys, hash_obj
from codetrials.pilot_appliance.reasons import (
    OWNER_CATEGORIES,
    REVIEW_CONFIDENCE_BUCKETS,
    REVIEW_STATES,
)

SCHEMA_VERSION = "1.0"

_NOTE_CATEGORIES: tuple[str, ...] = (
    "needs_owner", "awaiting_evidence", "duplicate", "expected_behavior", "confirmed_risk",
    "scheduled_fix", "none")


def build_review_state(findings: object, *, label: str = "local_demo") -> dict[str, object]:
    """Generate a default review state (all findings 'new') from the collected findings."""
    reviews: list[dict[str, object]] = []
    finding_list = _finding_list(findings)
    for finding in finding_list:
        reviews.append({
            "finding_hash": str(finding.get("finding_hash", "unknown")),
            "review_status_bucket": "new",
            "review_note_category": "none",
            "owner_category": str(finding.get("owner_category", "security_team")),
            "review_confidence_bucket": "unknown",
            "updated_at_bucket": "initial",
        })
    state: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": label,
        "review_count": len(reviews),
        "reviews": reviews,
        "reason_codes": ["ASSESSMENT_REVIEW_READY"],
        "limitations": [
            "review_records_status_buckets_and_note_categories_only",
            "no_raw_notes_or_real_identities",
        ],
    }
    state["review_state_hash"] = hash_obj(
        {k: v for k, v in state.items() if k != "review_state_hash"})
    if find_forbidden_keys(state):
        state["reason_codes"] = ["PILOT_PRIVACY_VIOLATION"]
    return state


def update_review(
    state: object,
    finding_hash: str,
    status: str,
    *,
    note_category: str = "none",
    owner_category: str = "security_team",
    confidence: str = "unknown",
    confirm: bool = False,
    label: str = "local_demo",
) -> dict[str, object]:
    """Apply a review update; dry-run by default, confirm-gated."""
    status = status if status in REVIEW_STATES else "new"
    note_category = note_category if note_category in _NOTE_CATEGORIES else "none"
    owner_category = owner_category if owner_category in OWNER_CATEGORIES else "security_team"
    confidence = confidence if confidence in REVIEW_CONFIDENCE_BUCKETS else "unknown"
    data = _copy_state(state)
    reviews = cast("list[dict[str, object]]", data.get("reviews", []))
    applied = False
    if confirm:
        for review in reviews:
            if str(review.get("finding_hash")) == finding_hash:
                review["review_status_bucket"] = status
                review["review_note_category"] = note_category
                review["owner_category"] = owner_category
                review["review_confidence_bucket"] = confidence
                review["updated_at_bucket"] = "updated"
                applied = True
                break
    result: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": label,
        "finding_hash": finding_hash,
        "requested_status_bucket": status,
        "executed": applied,
        "mode": "confirm" if confirm else "dry_run",
        "reason": (
            "review update applied" if applied
            else ("finding not found" if confirm
                  else "dry-run; pass --confirm to apply")),
        "reason_code": "ASSESSMENT_REVIEW_READY",
        "state": data if confirm else state,
    }
    if find_forbidden_keys({k: v for k, v in result.items() if k != "state"}):
        result["reason_code"] = "PILOT_PRIVACY_VIOLATION"
    return result


def review_summary(state: object, *, label: str = "local_demo") -> dict[str, object]:
    """Summarize a review state by status bucket."""
    reviews = _reviews(state)
    counts: dict[str, int] = {s: 0 for s in REVIEW_STATES}
    for review in reviews:
        bucket = str(review.get("review_status_bucket", "new"))
        if bucket in counts:
            counts[bucket] += 1
    reviewed = sum(v for k, v in counts.items() if k != "new")
    summary: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": label,
        "review_count": len(reviews),
        "reviewed_count": reviewed,
        "status_counts": counts,
        "reason_codes": ["ASSESSMENT_REVIEW_READY"],
        "limitations": ["summary_counts_status_buckets_only"],
    }
    summary["review_summary_hash"] = hash_obj(
        {k: v for k, v in summary.items() if k != "review_summary_hash"})
    return summary


def _finding_list(findings: object) -> list[dict[str, object]]:
    if isinstance(findings, dict):
        items = cast("dict[str, object]", findings).get("findings", [])
        if isinstance(items, list):
            return [cast("dict[str, object]", f) for f in cast("list[object]", items)
                    if isinstance(f, dict)]
    return []


def _reviews(state: object) -> list[dict[str, object]]:
    if isinstance(state, dict):
        items = cast("dict[str, object]", state).get("reviews", [])
        if isinstance(items, list):
            return [cast("dict[str, object]", r) for r in cast("list[object]", items)
                    if isinstance(r, dict)]
    return []


def _copy_state(state: object) -> dict[str, object]:
    if not isinstance(state, dict):
        return {"reviews": []}
    data = cast("dict[str, object]", state)
    reviews: list[dict[str, object]] = [r.copy() for r in _reviews(state)]
    copied = dict(data)
    copied["reviews"] = reviews
    return copied
