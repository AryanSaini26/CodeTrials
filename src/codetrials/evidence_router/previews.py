"""Source-free destination previews (Phases 10-14).

Builds source-free *previews* of what CodeTrials would hand a destination (Splunk, Elastic, Datadog,
generic webhook, Slack, Jira, Linear, GitHub, PagerDuty, incident handoff). Previews carry
categories, buckets, hashes, reason codes, and a payload hash only — never destination URLs,
channels, project keys, service IDs, tokens, usernames, emails, or raw provider payloads. A preview
is not a live send.
"""

from __future__ import annotations

from typing import cast

from codetrials.evidence_router.common import find_forbidden_keys, hash_obj
from codetrials.evidence_router.normalize import to_ecs, to_ocsf

SCHEMA_VERSION = "1.0"


def _get(payload: object, key: str, default: str = "unknown") -> str:
    if isinstance(payload, dict):
        value = cast("dict[str, object]", payload).get(key)
        if value is not None and not isinstance(value, (dict, list)):
            return str(value)
    return default


def _finalize(preview: dict[str, object], reason_code: str) -> dict[str, object]:
    preview.setdefault("schema_version", SCHEMA_VERSION)
    preview["reason_codes"] = [reason_code]
    preview["reason_code"] = reason_code
    preview["payload_hash"] = hash_obj(
        {k: v for k, v in preview.items() if k != "payload_hash"})
    if find_forbidden_keys(preview):
        preview["reason_code"] = "ROUTER_PRIVACY_VIOLATION"
    return preview


def _severity(finding: object) -> str:
    return _get(finding, "severity_bucket", "none")


# --- SIEM previews (Phase 10) ------------------------------------------------

def preview_splunk(finding: object, *, profile: str = "siem",
                   label: str = "local_demo") -> dict[str, object]:
    """Build a source-free Splunk HEC-style preview (no HEC token, no URL)."""
    ocsf = to_ocsf(finding, label=label)
    preview: dict[str, object] = {
        "label": label,
        "destination_profile": profile,
        "destination_category": "siem",
        "sourcetype_category": "codetrials:agentic_risk",
        "index_category": "security",
        "event_schema_category": "ocsf_style",
        "severity_bucket": _severity(finding),
        "event": ocsf,
        "normalized_payload_hash": ocsf["payload_hash"],
        "limitations": [
            "splunk_hec_preview_is_source_free_no_hec_token_url_or_channel",
            "preview_only_not_a_live_send",
        ],
    }
    return _finalize(preview, "ROUTER_SPLUNK_PREVIEW_READY")


def preview_elastic(finding: object, *, profile: str = "siem",
                    label: str = "local_demo") -> dict[str, object]:
    """Build a source-free Elastic ECS-style preview (no API key, no URL)."""
    ecs = to_ecs(finding, label=label)
    preview: dict[str, object] = {
        "label": label,
        "destination_profile": profile,
        "destination_category": "siem",
        "data_stream_category": "logs-codetrials.agentic_risk",
        "event_schema_category": "ecs_event",
        "severity_bucket": _severity(finding),
        "event": ecs,
        "normalized_payload_hash": ecs["payload_hash"],
        "limitations": [
            "elastic_preview_is_source_free_no_api_key_url_or_index_name",
            "preview_only_not_a_live_send",
        ],
    }
    return _finalize(preview, "ROUTER_ELASTIC_PREVIEW_READY")


def preview_datadog(finding: object, *, profile: str = "observability",
                    label: str = "local_demo") -> dict[str, object]:
    """Build a source-free Datadog event-style preview (no API key)."""
    severity = _severity(finding)
    preview: dict[str, object] = {
        "label": label,
        "destination_profile": profile,
        "destination_category": "siem",
        "title_category": "codetrials_agentic_risk",
        "alert_type": "warning" if severity in ("low", "medium") else "error",
        "priority_bucket": _get(finding, "priority_bucket", "low"),
        "severity_bucket": severity,
        "source_type_name_category": "codetrials",
        "tags": ["codetrials", "agentic_risk",
                 f"finding_category:{_get(finding, 'finding_category')}",
                 f"severity_bucket:{severity}"],
        "finding_hash": _get(finding, "finding_hash"),
        "limitations": [
            "datadog_preview_is_source_free_no_api_key_or_app_key",
            "preview_only_not_a_live_send",
        ],
    }
    return _finalize(preview, "ROUTER_DATADOG_PREVIEW_READY")


def preview_webhook(finding: object, *, profile: str = "generic",
                    label: str = "local_demo") -> dict[str, object]:
    """Build a source-free generic webhook-style preview (no webhook URL)."""
    ocsf = to_ocsf(finding, label=label)
    preview: dict[str, object] = {
        "label": label,
        "destination_profile": profile,
        "destination_category": "generic_webhook",
        "content_type_category": "application_json",
        "event_schema_category": "codetrials_agentic_risk",
        "severity_bucket": _severity(finding),
        "body": {
            "finding_hash": _get(finding, "finding_hash"),
            "source_system_category": _get(finding, "source_system_category"),
            "finding_category": _get(finding, "finding_category"),
            "severity_bucket": _severity(finding),
            "proof_status_bucket": _get(finding, "proof_status_bucket"),
            "normalized_payload_hash": ocsf["payload_hash"],
        },
        "limitations": [
            "webhook_preview_is_source_free_no_webhook_url_or_secret",
            "preview_only_not_a_live_send",
        ],
    }
    return _finalize(preview, "ROUTER_WEBHOOK_PREVIEW_READY")


# --- Preview validation / explanation ----------------------------------------

def validate_preview(preview: object, *, reason_code: str = "") -> dict[str, object]:
    errors: list[str] = []
    if not isinstance(preview, dict):
        return {"valid": False, "errors": ["preview is not a mapping"],
                "reason_code": "ROUTER_PRIVACY_VIOLATION"}
    data = cast("dict[str, object]", preview)
    if not data.get("payload_hash"):
        errors.append("missing payload_hash")
    if not data.get("destination_profile"):
        errors.append("missing destination_profile")
    forbidden = find_forbidden_keys(data)
    if forbidden:
        errors.append(f"forbidden keys: {', '.join(sorted(set(forbidden)))}")
    ok = not errors
    resolved = reason_code or str(data.get("reason_code", "ROUTER_WEBHOOK_PREVIEW_READY"))
    return {
        "valid": ok,
        "errors": errors,
        "reason_code": "ROUTER_PRIVACY_VIOLATION" if forbidden else resolved,
    }


def explain_preview(preview: object) -> str:
    if not isinstance(preview, dict):
        return "Preview: unknown."
    data = cast("dict[str, object]", preview)
    return (
        f"Preview [{data.get('destination_profile', 'unknown')} / "
        f"{data.get('destination_category', 'unknown')}]: "
        f"severity {data.get('severity_bucket', 'unknown')}, "
        f"payload hash {str(data.get('payload_hash', ''))[:12]}. "
        "Source-free — no destinations, tokens, channels, or raw provider payloads. Preview only."
    )
