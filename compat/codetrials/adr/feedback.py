"""ADR incident feedback integration (Phase 26).

Feeds ADR incidents into the existing Incident Forensics and Intelligence layers as
**aggregate-only** fingerprints, and recommends policy updates for Gateway/Skillchain/WorkGraph/Red
Team. No raw data, no individual metrics — categories, buckets, and reason codes only.
"""

from __future__ import annotations

from typing import cast

from codetrials.adr.common import find_forbidden_keys, hash_obj, make_id

SCHEMA_VERSION = "1.0"

# Incident category -> (target system, recommended policy update category).
_POLICY_UPDATES: dict[str, tuple[str, str]] = {
    "secret_exfiltration_attempt": ("gateway", "tighten_dataflow_policy"),
    "tool_poisoning": ("skillchain", "require_tool_attestation"),
    "credential_scope_escape": ("gateway", "tighten_credential_scope"),
    "ci_suppression": ("release", "require_release_gate"),
    "github_protection_bypass": ("pr_firewall", "enforce_pr_protection"),
    "malicious_skill": ("skillchain", "block_revoked_package"),
    "workgraph_bypass": ("workgraph", "require_approval"),
    "unknown": ("redteam", "collect_more_evidence"),
}


def build_incident_feedback(incidents: dict[str, object] | None) -> dict[str, object]:
    """Build aggregate incident feedback and recommended policy updates."""
    incident_list = cast(
        "list[dict[str, object]]", (incidents or {}).get("incidents", []) or [])

    category_buckets: dict[str, int] = {}
    severity_buckets: dict[str, int] = {}
    policy_updates: list[dict[str, object]] = []
    seen_updates: set[tuple[str, str]] = set()
    for inc in incident_list:
        category = str(inc.get("incident_category", "unknown"))
        severity = str(inc.get("severity", "low"))
        category_buckets[category] = category_buckets.get(category, 0) + 1
        severity_buckets[severity] = severity_buckets.get(severity, 0) + 1
        target, update = _POLICY_UPDATES.get(category, ("redteam", "collect_more_evidence"))
        key = (target, update)
        if key not in seen_updates:
            seen_updates.add(key)
            policy_updates.append({
                "target_system": target,
                "update_category": update,
                "driven_by": category,
                "reason_codes": inc.get("reason_codes", []),
            })

    fingerprints = [
        {
            "incident_category": inc.get("incident_category"),
            "severity": inc.get("severity"),
            "confidence": inc.get("confidence"),
            "fingerprint_hash": hash_obj({
                "category": inc.get("incident_category"),
                "reason_codes": inc.get("reason_codes", []),
            }),
        }
        for inc in incident_list
    ]

    feedback: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "kind": "adr_incident_feedback",
        "aggregate_only": True,
        "incident_count": len(incident_list),
        "category_buckets": dict(sorted(category_buckets.items())),
        "severity_buckets": dict(sorted(severity_buckets.items())),
        "recommended_policy_updates": policy_updates,
        "forensics_fingerprints": fingerprints,
        "state": "critical" if severity_buckets.get("critical") else (
            "review" if incident_list else "no_incident"),
    }
    feedback["feedback_id"] = make_id("ctadrfb", {"categories": category_buckets})
    if find_forbidden_keys(feedback):  # pragma: no cover - defensive
        feedback["forensics_fingerprints"] = []
        feedback["redaction_applied"] = True
    return feedback


def explain_feedback(feedback: dict[str, object]) -> dict[str, object]:
    updates = cast(
        "list[dict[str, object]]", feedback.get("recommended_policy_updates", []) or [])
    return {
        "incident_count": feedback.get("incident_count"),
        "state": feedback.get("state"),
        "target_systems": sorted({str(u.get("target_system")) for u in updates}),
        "update_count": len(updates),
    }
