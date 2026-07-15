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


# --- ChatOps previews (Phase 11) ---------------------------------------------

def _summary_text(finding: object) -> str:
    return (
        f"Agentic risk finding [{_get(finding, 'source_system_category')}]: "
        f"{_get(finding, 'finding_category')} at severity {_severity(finding)}.")


def preview_slack(finding: object, *, profile: str = "security-team",
                  label: str = "local_demo") -> dict[str, object]:
    """Build a source-free Slack Block Kit-style preview with a top-level text fallback."""
    severity = _severity(finding)
    summary = _summary_text(finding)
    blocks: list[dict[str, object]] = [
        {"type": "header", "text_category": "agentic_risk_alert"},
        {"type": "context", "severity_bucket": severity,
         "risk_bucket": _get(finding, "risk_bucket", "low")},
        {"type": "section", "block_category": "finding_summary", "text_category": summary},
        {"type": "section", "block_category": "why_it_matters",
         "text_category": "an AI coding-agent risk changed and needs attention"},
        {"type": "section", "block_category": "proof_status",
         "proof_status_bucket": _get(finding, "proof_status_bucket")},
        {"type": "section", "block_category": "recommended_next_action",
         "text_category": "review the signed evidence bundle and export proof"},
        {"type": "context", "block_category": "limitations",
         "text_category": "source-free preview; categories and buckets only"},
        {"type": "context", "block_category": "source_free_note",
         "text_category": "no source, names, URLs, channels, or tokens"},
    ]
    preview: dict[str, object] = {
        "label": label,
        "destination_profile": profile,
        "destination_category": "chatops",
        "alert_category": "agentic_risk_alert",
        "severity_bucket": severity,
        "text": summary,  # top-level accessibility fallback (source-free)
        "blocks": blocks,
        "finding_hash": _get(finding, "finding_hash"),
        "limitations": [
            "slack_preview_is_source_free_no_channel_ids_user_ids_emails_or_webhook_urls",
            "preview_only_not_a_live_send",
        ],
    }
    return _finalize(preview, "ROUTER_SLACK_PREVIEW_READY")


def preview_chatops_generic(finding: object, *, profile: str = "security-team",
                            label: str = "local_demo") -> dict[str, object]:
    """Build a source-free generic ChatOps preview."""
    preview: dict[str, object] = {
        "label": label,
        "destination_profile": profile,
        "destination_category": "chatops",
        "alert_category": "agentic_risk_alert",
        "severity_bucket": _severity(finding),
        "text": _summary_text(finding),
        "proof_status_bucket": _get(finding, "proof_status_bucket"),
        "finding_hash": _get(finding, "finding_hash"),
        "limitations": [
            "chatops_preview_is_source_free_no_channel_ids_or_webhook_urls",
            "preview_only_not_a_live_send",
        ],
    }
    return _finalize(preview, "ROUTER_SLACK_PREVIEW_READY")


# --- Ticketing previews (Phase 12) -------------------------------------------

_REMEDIATION_FOR: dict[str, str] = {
    "risk_drift": "require_proof_before_merge",
    "control_failure": "tighten_gateway_policy",
    "slo_breach": "require_github_check",
    "critical_exposure_path": "reduce_agent_scope",
    "blast_radius_increase": "reduce_agent_scope",
    "stale_authorization": "expire_authorization",
    "orphaned_agent": "expire_authorization",
    "overbroad_credential": "rotate_credential",
    "untrusted_mcp_tool": "block_untrusted_tool",
    "mcp_auth_regression": "require_mcp_auth",
    "agentic_change_without_proof": "require_proof_before_merge",
    "github_ci_scope_expansion": "require_github_check",
    "scanner_evidence_missing": "require_github_check",
    "adr_incident": "open_security_review",
    "trust_gap": "refresh_trust_evidence",
    "proof_failure": "open_security_review",
}


def _remediation_category(finding: object) -> str:
    return _REMEDIATION_FOR.get(_get(finding, "finding_category"), "unknown")


def _acceptance_criteria(finding: object) -> list[str]:
    return [
        "signed_evidence_bundle_present_and_verified",
        f"finding_category_{_get(finding, 'finding_category')}_no_longer_reproduces",
        "export_proof_verifies_after_remediation",
    ]


def _ticket_body(finding: object, *, profile: str, category: str) -> dict[str, object]:
    return {
        "label": _get(finding, "label", "local_demo"),
        "destination_profile": profile,
        "ticket_category": category,
        "title_category": "agentic_risk_remediation",
        "summary_category": _summary_text(finding),
        "severity_bucket": _severity(finding),
        "priority_bucket": _get(finding, "priority_bucket", "low"),
        "affected_surface_bucket": _get(finding, "source_system_category"),
        "evidence_hashes": _related_hashes(finding),
        "proof_status_bucket": _get(finding, "proof_status_bucket"),
        "recommended_remediation_category": _remediation_category(finding),
        "acceptance_criteria": _acceptance_criteria(finding),
        "finding_hash": _get(finding, "finding_hash"),
        "limitations": [
            "ticket_preview_is_source_free_no_project_keys_team_ids_repo_names_urls_or_users",
            "preview_only_not_a_live_send",
        ],
    }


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


def preview_jira(finding: object, *, profile: str = "engineering",
                 label: str = "local_demo") -> dict[str, object]:
    """Build a source-free Jira ticket preview (no project key, no URL)."""
    preview = _ticket_body(finding, profile=profile, category="agentic_risk_remediation")
    preview["destination_category"] = "ticketing"
    preview["issue_type_category"] = "task"
    return _finalize(preview, "ROUTER_JIRA_PREVIEW_READY")


def preview_linear(finding: object, *, profile: str = "engineering",
                   label: str = "local_demo") -> dict[str, object]:
    """Build a source-free Linear ticket preview (no team ID, no URL)."""
    preview = _ticket_body(finding, profile=profile, category="agentic_risk_remediation")
    preview["destination_category"] = "ticketing"
    preview["priority_scale_bucket"] = _severity(finding)
    return _finalize(preview, "ROUTER_LINEAR_PREVIEW_READY")


def preview_github_issue(finding: object, *, profile: str = "engineering",
                         label: str = "local_demo") -> dict[str, object]:
    """Build a source-free GitHub issue preview (no repo name, no URL)."""
    preview = _ticket_body(finding, profile=profile, category="agentic_risk_remediation")
    preview["destination_category"] = "github"
    preview["label_categories"] = ["security", "agentic-risk", _severity(finding)]
    return _finalize(preview, "ROUTER_GITHUB_PREVIEW_READY")


# --- Incident-response previews (Phase 13) -----------------------------------

_RESPONSE_FOR: dict[str, str] = {
    "critical_exposure_path": "contain_and_reduce_scope",
    "blast_radius_increase": "contain_and_reduce_scope",
    "proof_failure": "block_and_review",
    "adr_incident": "activate_incident_response",
    "stale_authorization": "expire_and_rotate",
    "untrusted_mcp_tool": "quarantine_tool",
}


def preview_pagerduty(finding: object, *, profile: str = "security-team",
                      label: str = "local_demo") -> dict[str, object]:
    """Build a source-free PagerDuty event-style preview (no service ID, no routing key)."""
    severity = _severity(finding)
    preview: dict[str, object] = {
        "label": label,
        "destination_profile": profile,
        "destination_category": "incident_response",
        "event_action_category": "trigger",
        "incident_category": "agentic_risk_incident",
        "severity_bucket": severity,
        "urgency_bucket": "high" if severity in ("high", "critical") else "low",
        "trigger_reason_category": _get(finding, "finding_category"),
        "evidence_hashes": _related_hashes(finding),
        "recommended_response_category": _RESPONSE_FOR.get(
            _get(finding, "finding_category"), "review"),
        "proof_status_bucket": _get(finding, "proof_status_bucket"),
        "finding_hash": _get(finding, "finding_hash"),
        "limitations": [
            "pagerduty_preview_is_source_free_no_service_ids_routing_keys_urls_or_users",
            "preview_only_not_a_live_send",
        ],
    }
    return _finalize(preview, "ROUTER_PAGERDUTY_PREVIEW_READY")


def preview_incident_handoff(finding: object, *, profile: str = "security-team",
                             label: str = "local_demo") -> dict[str, object]:
    """Build a source-free incident-response handoff preview."""
    preview: dict[str, object] = {
        "label": label,
        "destination_profile": profile,
        "destination_category": "incident_response",
        "incident_category": "agentic_risk_incident",
        "severity_bucket": _severity(finding),
        "trigger_reason_category": _get(finding, "finding_category"),
        "evidence_hashes": _related_hashes(finding),
        "recommended_response_category": _RESPONSE_FOR.get(
            _get(finding, "finding_category"), "review"),
        "proof_status_bucket": _get(finding, "proof_status_bucket"),
        "handoff_checklist": [
            "confirm_signed_evidence_bundle",
            "verify_export_proof",
            "assign_owner_category",
        ],
        "finding_hash": _get(finding, "finding_hash"),
        "limitations": [
            "incident_handoff_preview_is_source_free_categories_and_hashes_only",
            "preview_only_not_a_live_send",
        ],
    }
    return _finalize(preview, "ROUTER_PAGERDUTY_PREVIEW_READY")


# --- GitHub workflow previews (Phase 14) -------------------------------------

def preview_github_check(finding: object, *, profile: str = "github-check",
                         label: str = "local_demo") -> dict[str, object]:
    """Build a source-free GitHub check-run-style preview (no repo name, no URL)."""
    severity = _severity(finding)
    proof = _get(finding, "proof_status_bucket")
    conclusion = "success" if proof == "valid" and severity in ("none", "low") else (
        "failure" if proof == "invalid" or severity == "critical" else "neutral")
    preview: dict[str, object] = {
        "label": label,
        "destination_profile": profile,
        "destination_category": "github",
        "check_name_category": "codetrials_agentic_risk",
        "status_category": "completed",
        "conclusion": conclusion,
        "severity_bucket": severity,
        "output": {
            "title_category": "agentic_risk_finding",
            "summary_category": _summary_text(finding),
            "proof_status_bucket": proof,
        },
        "finding_hash": _get(finding, "finding_hash"),
        "limitations": [
            "github_check_preview_is_source_free_no_repo_names_shas_or_urls",
            "preview_only_not_a_live_send",
        ],
    }
    return _finalize(preview, "ROUTER_GITHUB_PREVIEW_READY")


def render_github_pr_comment(finding: object, *, label: str = "local_demo") -> str:
    """Render a source-free GitHub PR comment (markdown, no repo/URL/user)."""
    severity = _severity(finding)
    proof = _get(finding, "proof_status_bucket")
    lines = [
        "## CodeTrials Evidence Router — agentic risk finding",
        "",
        f"- **Source system:** `{_get(finding, 'source_system_category')}`",
        f"- **Finding category:** `{_get(finding, 'finding_category')}`",
        f"- **Severity bucket:** `{severity}`",
        f"- **Proof status:** `{proof}`",
        f"- **Finding hash:** `{_get(finding, 'finding_hash')[:16]}`",
        "",
        "Source-free preview: categories, buckets, and hashes only — no source, names, URLs, or "
        "destinations. Preview only; not a live comment.",
        "",
        f"<!-- reason_code: ROUTER_GITHUB_PREVIEW_READY label: {label} -->",
    ]
    return "\n".join(lines) + "\n"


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
