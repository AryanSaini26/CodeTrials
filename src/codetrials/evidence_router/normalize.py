"""OCSF-style and ECS-style normalization (Phases 8-9).

Generates source-free OCSF-style and ECS-style JSON events from a finding. The events carry
categories, buckets, hashes, reason codes, and a ``codetrials`` custom namespace only — never
source, diffs, prompts, logs, traces, paths, names, URLs, emails, secrets, tokens, or destinations.
These are schema-shaped *previews*, not live provider payloads.
"""

from __future__ import annotations

from typing import cast

from codetrials.evidence_router.common import find_forbidden_keys, hash_obj
from codetrials.evidence_router.reasons import risk_rank

SCHEMA_VERSION = "1.0"

# Finding category -> OCSF-style event schema category.
_OCSF_EVENT_FOR: dict[str, str] = {
    "risk_drift": "ocsf_detection_finding",
    "control_failure": "ocsf_detection_finding",
    "slo_breach": "ocsf_detection_finding",
    "critical_exposure_path": "ocsf_security_finding",
    "blast_radius_increase": "ocsf_security_finding",
    "stale_authorization": "ocsf_iam_analysis_finding",
    "orphaned_agent": "ocsf_iam_analysis_finding",
    "overbroad_credential": "ocsf_iam_analysis_finding",
    "untrusted_mcp_tool": "ocsf_application_security_posture",
    "mcp_auth_regression": "ocsf_application_security_posture",
    "agentic_change_without_proof": "ocsf_security_finding",
    "github_ci_scope_expansion": "ocsf_security_finding",
    "scanner_evidence_missing": "ocsf_security_finding",
    "adr_incident": "ocsf_incident_finding",
    "trust_gap": "ocsf_security_finding",
    "proof_failure": "ocsf_security_finding",
}

# OCSF-style severity id mapping (source-free bucket -> numeric id).
_OCSF_SEVERITY_ID: dict[str, int] = {
    "none": 1, "low": 2, "medium": 3, "high": 4, "critical": 5, "unknown": 0}


def _get(payload: object, key: str, default: str = "unknown") -> str:
    if isinstance(payload, dict):
        value = cast("dict[str, object]", payload).get(key)
        if value is not None and not isinstance(value, (dict, list)):
            return str(value)
    return default


def _codetrials_namespace(finding: object) -> dict[str, object]:
    return {
        "finding_hash": _get(finding, "finding_hash"),
        "source_system_category": _get(finding, "source_system_category"),
        "finding_category": _get(finding, "finding_category"),
        "severity_bucket": _get(finding, "severity_bucket"),
        "risk_bucket": _get(finding, "risk_bucket"),
        "proof_status_bucket": _get(finding, "proof_status_bucket"),
        "control_category": _get(finding, "control_category"),
        "drift_category": _get(finding, "drift_category"),
        "exposure_path_bucket": _get(finding, "exposure_path_bucket"),
        "blast_radius_bucket": _get(finding, "blast_radius_bucket"),
        "label": _get(finding, "label", "local_demo"),
    }


def to_ocsf(finding: object, *, label: str = "local_demo") -> dict[str, object]:
    """Build a source-free OCSF-style event from a finding."""
    category = _get(finding, "finding_category", "unknown_finding")
    event_category = _OCSF_EVENT_FOR.get(category, "ocsf_security_finding")
    severity = _get(finding, "severity_bucket", "none")
    event: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": label,
        "event_schema_category": event_category,
        "category_name": "Findings",
        "class_name_category": event_category,
        "activity_name_category": "create",
        "severity_bucket": severity,
        "severity_id": _OCSF_SEVERITY_ID.get(severity, 0),
        "status_category": "new",
        "finding_info_category": category,
        "metadata": {
            "product_category": "codetrials_evidence_router",
            "version": SCHEMA_VERSION,
            "profiles": ["codetrials_agentic_risk"],
        },
        "codetrials": _codetrials_namespace(finding),
        "reason_codes": ["ROUTER_OCSF_EVENT_READY"],
        "reason_code": "ROUTER_OCSF_EVENT_READY",
        "limitations": [
            "ocsf_style_event_is_source_free_categories_buckets_and_hashes_only",
            "not_a_live_provider_payload",
        ],
    }
    event["payload_hash"] = hash_obj({k: v for k, v in event.items() if k != "payload_hash"})
    return event


def to_ecs(finding: object, *, label: str = "local_demo") -> dict[str, object]:
    """Build a source-free ECS-style event from a finding."""
    category = _get(finding, "finding_category", "unknown_finding")
    severity = _get(finding, "severity_bucket", "none")
    event: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": label,
        "event_schema_category": "ecs_event",
        "event": {
            "kind": "alert",
            "category_bucket": "configuration",
            "type_bucket": "info",
            "outcome_bucket": _get(finding, "proof_status_bucket", "unknown"),
            "severity_id": _OCSF_SEVERITY_ID.get(severity, 0),
        },
        "labels": {
            "source_system_category": _get(finding, "source_system_category"),
            "finding_category": category,
            "label": label,
        },
        "tags": ["codetrials", "agentic_risk", category],
        "risk": {
            "calculated_level_bucket": severity,
            "calculated_score_norm_bucket": _get(finding, "risk_bucket", "low"),
        },
        "rule": {
            "category": "codetrials_agentic_risk",
            "ruleset_category": _get(finding, "finding_category"),
        },
        "related": {"hash": _related_hashes(finding)},
        "codetrials": _codetrials_namespace(finding),
        "reason_codes": ["ROUTER_ECS_EVENT_READY"],
        "reason_code": "ROUTER_ECS_EVENT_READY",
        "limitations": [
            "ecs_style_event_is_source_free_and_uses_codetrials_custom_namespace",
            "not_a_live_provider_payload",
        ],
    }
    event["payload_hash"] = hash_obj({k: v for k, v in event.items() if k != "payload_hash"})
    return event


def _related_hashes(finding: object) -> list[str]:
    hashes: list[str] = []
    if isinstance(finding, dict):
        data = cast("dict[str, object]", finding)
        fhash = data.get("finding_hash")
        if fhash:
            hashes.append(str(fhash))
        artifact_hashes = data.get("artifact_hashes")
        if isinstance(artifact_hashes, list):
            hashes.extend(str(h) for h in cast("list[object]", artifact_hashes))
    return hashes


def validate_event(event: object, *, kind: str) -> dict[str, object]:
    errors: list[str] = []
    ready = "ROUTER_OCSF_EVENT_READY" if kind == "ocsf" else "ROUTER_ECS_EVENT_READY"
    if not isinstance(event, dict):
        return {"valid": False, "errors": ["event is not a mapping"], "reason_code": ready}
    data = cast("dict[str, object]", event)
    if not data.get("event_schema_category"):
        errors.append("missing event_schema_category")
    if not data.get("payload_hash"):
        errors.append("missing payload_hash")
    if "codetrials" not in data:
        errors.append("missing codetrials custom namespace")
    forbidden = find_forbidden_keys(data)
    if forbidden:
        errors.append(f"forbidden keys: {', '.join(sorted(set(forbidden)))}")
    ok = not errors
    return {
        "valid": ok,
        "errors": errors,
        "reason_code": "ROUTER_PRIVACY_VIOLATION" if forbidden else ready,
    }


def explain_event(event: object, *, kind: str) -> str:
    if not isinstance(event, dict):
        return f"{kind.upper()} event: unknown."
    data = cast("dict[str, object]", event)
    codetrials = data.get("codetrials")
    severity = data.get("severity_bucket") or (
        cast("dict[str, object]", codetrials).get("severity_bucket")
        if isinstance(codetrials, dict) else "unknown")
    return (
        f"{kind.upper()} event [{data.get('event_schema_category', 'unknown')}]: "
        f"severity {severity}, payload hash {str(data.get('payload_hash', ''))[:12]}. "
        "Source-free categories, buckets, and hashes only — not a live provider payload."
    )


def worst_severity(*buckets: str) -> str:
    known = [b for b in buckets if b not in ("unknown", "none", "")]
    if not known:
        return "none"
    return max(known, key=risk_rank)
