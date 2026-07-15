# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false, reportOperatorIssue=false
"""Batch 10: Evidence Router dry-run/confirm-gated export scaffolds (no live network)."""

from __future__ import annotations

from codetrials.evidence_router import exports, finding, previews
from codetrials.evidence_router.common import find_forbidden_keys
from codetrials.evidence_router.privacy import assert_router_public_artifact, find_raw_router_keys


def _preview() -> dict[str, object]:
    f = finding.normalize_finding({
        "source_system_category": "control_tower", "finding_category": "risk_drift",
        "severity_bucket": "critical", "proof_status_bucket": "valid"})
    return previews.preview_slack(f)


def test_dry_run_default_never_executes() -> None:
    result = exports.export("slack", "security-team", _preview())
    assert result["executed"] is False
    assert result["export_mode_bucket"] == "dry_run"
    assert result["reason_code"] == "ROUTER_EXPORT_DRY_RUN_READY"
    assert find_forbidden_keys(result) == []
    assert find_raw_router_keys(result) == []
    assert_router_public_artifact(result, source="export.json")


def test_confirm_without_allow_live_is_blocked() -> None:
    result = exports.export("slack", "security-team", _preview(), confirm=True, allow_live=False)
    assert result["executed"] is False
    assert result["reason_code"] == "ROUTER_EXPORT_CONFIRM_REQUIRED"


def test_confirm_with_default_transport_records_intent_not_delivery() -> None:
    result = exports.export("slack", "security-team", _preview(), confirm=True, allow_live=True)
    assert result["executed"] is False
    assert result["recorded_intent"] is True


def test_confirm_with_mock_transport_records_delivery_no_network() -> None:
    for dest in exports.MOCK_DESTINATIONS:
        result = exports.export(
            dest, "security-team", _preview(), confirm=True, allow_live=True,
            transport=exports.mock_transport_for(dest))
        assert result["executed"] is True
        assert result["transport_category"] == f"mock_{dest}"
        assert find_forbidden_keys(result) == []


def test_secret_env_names_present_never_values() -> None:
    status = exports.secret_env_status(
        "slack-security", env={"CODETRIALS_SLACK_BOT_TOKEN": "xoxb-do-not-store"})
    assert status == {"CODETRIALS_SLACK_BOT_TOKEN": True}
    absent = exports.secret_env_status("slack-security", env={})
    assert absent == {"CODETRIALS_SLACK_BOT_TOKEN": False}
    # The result records presence booleans only; no value ever appears.
    result = exports.export(
        "slack", "security-team", _preview(), confirm=True, allow_live=True,
        transport=exports.mock_transport_for("slack"),
        env={"CODETRIALS_SLACK_BOT_TOKEN": "xoxb-secret"})
    import json
    assert "xoxb-secret" not in json.dumps(result)
    assert result["secret_env_names_present"] == {"CODETRIALS_SLACK_BOT_TOKEN": True}
