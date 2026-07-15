"""Source-free alert and ticket export previews (Phase 12).

Builds source-free alert/ticket *previews* and dry-run, confirm-gated export scaffolds for common
destinations (Slack, Jira, Linear, GitHub Issues, PagerDuty, Splunk, Elastic, Datadog, generic
webhook). It is not SIEM/SOAR/ticketing: it never opens a real ticket, sends a real event, or calls
an external service. Previews and exports carry categories and buckets only — never destinations,
webhook URLs, channels, tokens, or identifiers.
"""

from __future__ import annotations

from typing import cast

from codetrials.control_tower.common import find_forbidden_keys, hash_obj
from codetrials.control_tower.reasons import (
    ALERT_PROFILES,
    EXPORT_PROFILES,
    TICKET_PROFILES,
)

SCHEMA_VERSION = "1.0"


def _get(payload: object, key: str, default: str = "unknown") -> str:
    if isinstance(payload, dict):
        value = cast("dict[str, object]", payload).get(key)
        if value is not None:
            return str(value)
    return default


def _severity_for(drift: object, slo: object) -> str:
    worst = _get(drift, "worst_drift_severity_bucket", "none")
    if _get(slo, "breached_count", "0") not in ("0", "unknown") and worst in ("none", "low"):
        return "high"
    return worst


def build_alert_preview(
    profile: str,
    *,
    snapshot: object = None,
    drift: object = None,
    slo: object = None,
    triage: object = None,
    label: str = "local_demo",
) -> dict[str, object]:
    """Build a source-free alert preview for an audience profile."""
    profile = profile if profile in ALERT_PROFILES else "security-team"
    severity = _severity_for(drift, slo)
    preview: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": label,
        "alert_profile": profile,
        "alert_category": "agentic_risk_drift",
        "severity_bucket": severity if severity != "none" else "low",
        "snapshot_hash": _get(snapshot, "snapshot_hash"),
        "drift_severity_bucket": _get(drift, "worst_drift_severity_bucket", "none"),
        "breached_slo_count_bucket": _count_bucket(_get(slo, "breached_count", "0")),
        "top_priority_bucket": _get(triage, "top_priority_bucket", "low"),
        "summary_category": "posture_changed" if _get(
            drift, "drift_count", "0") not in ("0", "unknown") else "posture_stable",
        "reason_codes": ["CONTROL_TOWER_ALERT_PREVIEW_READY"],
        "reason_code": "CONTROL_TOWER_ALERT_PREVIEW_READY",
    }
    preview["artifact_hash"] = hash_obj(preview)
    if find_forbidden_keys(preview):
        preview["reason_code"] = "CONTROL_TOWER_PRIVACY_VIOLATION"
    return preview


def build_ticket_preview(
    profile: str,
    *,
    snapshot: object = None,
    triage: object = None,
    mobilization: object = None,
    label: str = "local_demo",
) -> dict[str, object]:
    """Build a source-free ticket preview for an audience profile."""
    profile = profile if profile in TICKET_PROFILES else "engineering"
    mob = cast("dict[str, object]", mobilization) if isinstance(mobilization, dict) else {}
    action_categories = [
        str(cast("dict[str, object]", a).get("mobilization_category"))
        for a in cast("list[object]", mob.get("actions", [])) if isinstance(a, dict)]
    preview: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": label,
        "ticket_profile": profile,
        "ticket_category": "agentic_risk_remediation",
        "priority_bucket": _get(triage, "top_priority_bucket", "low"),
        "snapshot_hash": _get(snapshot, "snapshot_hash"),
        "remediation_categories": action_categories,
        "item_count_bucket": _count_bucket(_get(triage, "item_count", "0")),
        "reason_codes": ["CONTROL_TOWER_TICKET_PREVIEW_READY"],
        "reason_code": "CONTROL_TOWER_TICKET_PREVIEW_READY",
    }
    preview["artifact_hash"] = hash_obj(preview)
    if find_forbidden_keys(preview):
        preview["reason_code"] = "CONTROL_TOWER_PRIVACY_VIOLATION"
    return preview


def _count_bucket(value: str) -> str:
    try:
        count = int(value)
    except (TypeError, ValueError):
        return "unknown"
    if count == 0:
        return "none"
    if count <= 2:
        return "few"
    if count <= 5:
        return "several"
    return "many"


def export(
    kind: str, profile: str, preview: object, *,
    confirmed: bool = False, allow_live: bool = False,
) -> dict[str, object]:
    """Prepare a dry-run, confirm-gated export. Never calls an external service.

    ``allow_live=False`` (the safe default) always returns a dry-run scaffold. Even with
    ``allow_live`` and ``confirmed``, this module makes no network call — it only records the intent
    of a source-free payload so an out-of-band operator can wire it into their own transport.
    """
    profile = profile if profile in EXPORT_PROFILES else "generic_webhook"
    data = cast("dict[str, object]", preview) if isinstance(preview, dict) else {}
    base: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "kind": kind,
        "export_profile": profile,
        "preview_hash": str(data.get("artifact_hash", "unknown")),
        "executed": False,
        "dry_run": True,
    }
    if not allow_live or not confirmed:
        base["reason"] = "export is dry-run and confirm-gated; live delivery is disabled"
        base["reason_code"] = "CONTROL_TOWER_EXPORT_DRY_RUN_READY"
        return base
    base["recorded_intent"] = True
    base["reason"] = "source-free payload recorded for an out-of-band transport; no live call made"
    base["reason_code"] = "CONTROL_TOWER_EXPORT_CONFIRM_REQUIRED"
    return base


def validate_preview(preview: object) -> dict[str, object]:
    if not isinstance(preview, dict):
        return {"valid": False, "forbidden": [],
                "reason_code": "CONTROL_TOWER_ALERT_PREVIEW_READY"}
    data = cast("dict[str, object]", preview)
    forbidden = find_forbidden_keys(data)
    ok = not forbidden and ("alert_profile" in data or "ticket_profile" in data)
    return {
        "valid": ok,
        "forbidden": forbidden,
        "reason_code": (
            "CONTROL_TOWER_PRIVACY_VIOLATION" if forbidden else (
                "CONTROL_TOWER_ALERT_PREVIEW_READY" if "alert_profile" in data
                else "CONTROL_TOWER_TICKET_PREVIEW_READY")),
    }


def explain_preview(preview: object) -> str:
    if not isinstance(preview, dict):
        return "Export preview: unknown."
    data = cast("dict[str, object]", preview)
    profile = data.get("alert_profile", data.get("ticket_profile", "unknown"))
    return (
        f"Export preview [{profile}]: {data.get('alert_category', data.get('ticket_category'))}, "
        f"priority/severity {data.get('severity_bucket', data.get('priority_bucket', 'low'))}. "
        "Categories and buckets only — no destinations, webhook URLs, channels, or tokens. "
        "Dry-run and confirm-gated; never calls an external service."
    )
