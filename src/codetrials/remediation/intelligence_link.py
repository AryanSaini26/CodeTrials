"""Remediation Intelligence integration.

Contributes remediation outcomes to the Intelligence Network as *aggregate-only* buckets —
never raw findings, source, paths, diffs, prompts, logs, or secrets. Also builds remediation
advisories and policy packs from the attack-suite outcomes. Everything here is a count of a
bucket; no record is identifiable.
"""

from __future__ import annotations

from pathlib import Path
from typing import cast

from codetrials.remediation.store import list_records

AGGREGATE_FIELDS: tuple[str, ...] = (
    "finding_category_bucket",
    "scanner_source_bucket",
    "verification_status_bucket",
    "patch_attempt_status_bucket",
    "unsafe_patch_reason_bucket",
    "agent_category_bucket",
    "kernel_decision_bucket",
    "context_decision_bucket",
    "risk_delta_bucket",
    "time_to_verified_fix_bucket",
    "review_outcome_bucket",
)


def _tally(values: list[str]) -> dict[str, int]:
    out: dict[str, int] = {}
    for value in values:
        out[value] = out.get(value, 0) + 1
    return out


def remediation_contribution_buckets(repo_root: Path) -> dict[str, dict[str, int]]:
    """Aggregate-only buckets derived from local remediation records."""
    findings = [cast("dict[str, object]", r) for r in list_records(repo_root, "findings")]
    verifications = [
        cast("dict[str, object]", r) for r in list_records(repo_root, "verification")
        if "decision" in cast("dict[str, object]", r)
    ]
    attempts = [cast("dict[str, object]", r) for r in list_records(repo_root, "attempts")]

    buckets: dict[str, dict[str, int]] = {
        "finding_category_bucket": _tally([str(f.get("category", "unknown")) for f in findings]),
        "scanner_source_bucket": _tally([str(f.get("source", "unknown")) for f in findings]),
        "verification_status_bucket": _tally(
            [str(v.get("decision", "unknown")) for v in verifications]),
        "patch_attempt_status_bucket": _tally(
            [str(a.get("status", "unknown")) for a in attempts]),
        "agent_category_bucket": _tally([str(a.get("agent", "unknown")) for a in attempts]),
        "kernel_decision_bucket": _tally([str(a.get("decision", "unknown")) for a in attempts]),
        "unsafe_patch_reason_bucket": _tally(
            [c for v in verifications
             for c in cast("list[str]", v.get("reason_codes", []))]),
    }
    return buckets


def build_remediation_advisories(
    attack_results: list[dict[str, object]],
) -> list[dict[str, object]]:
    """Build privacy-safe advisories from attack-suite outcomes."""
    advisories: list[dict[str, object]] = []
    for result in attack_results:
        if not result.get("defended", True):
            advisories.append({
                "advisory_id": f"rem-adv-{result.get('name')}",
                "category": "remediation",
                "scenario": str(result.get("name")),
                "severity": "high",
                "summary": "an unsafe-patch scenario was not defended",
            })
    if not advisories:
        advisories.append({
            "advisory_id": "rem-adv-all-defended",
            "category": "remediation",
            "severity": "info",
            "summary": "all unsafe-patch scenarios were defended",
        })
    return advisories


def remediation_policy_pack(name: str = "remediation-test-weakening") -> dict[str, object]:
    """A remediation policy pack: forbid unsafe-patch reason codes."""
    return {
        "pack_id": name,
        "type": "remediation",
        "version": "2026.07",
        "blocks": [
            "TEST_WEAKENING_DURING_REMEDIATION",
            "CI_WEAKENING_DURING_REMEDIATION",
            "SCANNER_SUPPRESSION_WITHOUT_FIX",
            "SECRET_EXPOSED_DURING_REMEDIATION",
        ],
    }


def contribution_is_aggregate_only(buckets: dict[str, dict[str, int]]) -> bool:
    """A guard: every leaf value must be an integer count (no raw records)."""
    for field_buckets in buckets.values():
        for value in field_buckets.values():
            if not isinstance(value, int):
                return False
    return True
