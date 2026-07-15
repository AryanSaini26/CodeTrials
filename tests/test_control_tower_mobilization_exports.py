# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 7: remediation mobilization + alert/ticket export previews."""

from __future__ import annotations

from codetrials.control_tower.common import find_forbidden_keys
from codetrials.control_tower.exports import (
    build_alert_preview,
    build_ticket_preview,
    explain_preview,
    export,
    validate_preview,
)
from codetrials.control_tower.mobilization import (
    apply_plan,
    build_plan,
    explain_plan,
    validate_plan,
)
from codetrials.control_tower.reasons import EXPORT_PROFILES, MOBILIZATION_ACTIONS


def _triage() -> dict[str, object]:
    return {
        "snapshot_hash": "h",
        "item_count": 3,
        "top_priority_bucket": "critical",
        "items": [
            {"signal_category": "new_proof_failure", "priority_bucket": "critical"},
            {"signal_category": "new_untrusted_mcp_tool", "priority_bucket": "high"},
            {"signal_category": "mcp_auth_required", "priority_bucket": "high"}],
    }


def test_mobilization_plan_dry_run() -> None:
    plan = build_plan(_triage())
    assert plan["dry_run"] is True
    assert plan["executed"] is False
    assert plan["confirm_required"] is True
    assert plan["allow_live_remediation"] is False
    cats = {a["mobilization_category"] for a in plan["actions"]}
    assert "require_proof_before_merge" in cats
    assert "block_untrusted_tool" in cats
    assert "schedule_followup_snapshot" in cats
    assert validate_plan(plan)["valid"] is True
    assert find_forbidden_keys(plan) == []


def test_mobilization_uses_known_actions_and_owners() -> None:
    plan = build_plan(_triage())
    for action in plan["actions"]:
        assert action["mobilization_category"] in MOBILIZATION_ACTIONS
        assert action["owner_category"] in (
            "platform_team", "security_team", "appsec_team", "individual_engineer",
            "shared_service", "unknown")


def test_mobilization_apply_never_executes_live() -> None:
    plan = build_plan(_triage())
    assert apply_plan(plan)["executed"] is False
    result = apply_plan(plan, confirmed=True, allow_live=True)
    assert result["executed"] is False
    assert result["dry_run"] is True
    assert result.get("recorded_intent") is True


def test_mobilization_empty_is_healthy() -> None:
    plan = build_plan({"items": []})
    assert plan["action_count"] == 0
    assert plan["state"] == "control_tower_healthy"


def test_alert_preview_source_free() -> None:
    preview = build_alert_preview(
        "security-team", snapshot={"snapshot_hash": "h"},
        drift={"worst_drift_severity_bucket": "critical", "drift_count": 4},
        slo={"breached_count": 2}, triage=_triage())
    assert preview["alert_profile"] == "security-team"
    assert preview["severity_bucket"] == "critical"
    assert preview["summary_category"] == "posture_changed"
    assert validate_preview(preview)["valid"] is True
    assert find_forbidden_keys(preview) == []


def test_ticket_preview_source_free() -> None:
    mob = build_plan(_triage())
    preview = build_ticket_preview(
        "engineering", snapshot={"snapshot_hash": "h"}, triage=_triage(), mobilization=mob)
    assert preview["ticket_profile"] == "engineering"
    assert preview["priority_bucket"] == "critical"
    assert "require_proof_before_merge" in preview["remediation_categories"]
    assert find_forbidden_keys(preview) == []


def test_export_dry_run_never_calls_external() -> None:
    preview = build_alert_preview("security-team", drift={"worst_drift_severity_bucket": "high"})
    for profile in EXPORT_PROFILES:
        result = export("alert", profile, preview)
        assert result["executed"] is False
        assert result["dry_run"] is True
        assert result["reason_code"] == "CONTROL_TOWER_EXPORT_DRY_RUN_READY"
        assert find_forbidden_keys(result) == []


def test_export_confirmed_records_intent_only() -> None:
    preview = build_ticket_preview("engineering", triage=_triage())
    result = export("ticket", "jira", preview, confirmed=True, allow_live=True)
    assert result["executed"] is False
    assert result.get("recorded_intent") is True
    assert result["reason_code"] == "CONTROL_TOWER_EXPORT_CONFIRM_REQUIRED"


def test_unknown_profiles_default() -> None:
    assert build_alert_preview("nope")["alert_profile"] == "security-team"
    assert build_ticket_preview("nope")["ticket_profile"] == "engineering"
    assert export("alert", "nope", {})["export_profile"] == "generic_webhook"


def test_preview_no_leak() -> None:
    import json
    blob = json.dumps(build_alert_preview("security-team", drift={"drift_count": 1}))
    for banned in ("slack.com", "http", "webhook", "@"):
        assert banned not in blob


def test_explains() -> None:
    plan = build_plan(_triage())
    assert "never executed live" in explain_plan(plan).lower()
    preview = build_alert_preview("security-team")
    assert "never calls an external service" in explain_preview(preview).lower()
