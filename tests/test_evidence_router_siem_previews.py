# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false, reportOperatorIssue=false
"""Batch 6: Evidence Router SIEM previews."""

from __future__ import annotations

import json

from codetrials.evidence_router import finding, previews
from codetrials.evidence_router.common import find_forbidden_keys
from codetrials.evidence_router.privacy import assert_router_public_artifact, find_raw_router_keys

_BUILDERS = (
    ("splunk", previews.preview_splunk, "ROUTER_SPLUNK_PREVIEW_READY"),
    ("elastic", previews.preview_elastic, "ROUTER_ELASTIC_PREVIEW_READY"),
    ("datadog", previews.preview_datadog, "ROUTER_DATADOG_PREVIEW_READY"),
    ("webhook", previews.preview_webhook, "ROUTER_WEBHOOK_PREVIEW_READY"),
)


def _finding(severity: str = "critical") -> dict[str, object]:
    return finding.normalize_finding({
        "source_system_category": "control_tower", "finding_category": "risk_drift",
        "severity_bucket": severity, "proof_status_bucket": "valid"})


def test_all_siem_previews_generate_and_are_source_free() -> None:
    f = _finding()
    for _, build, reason in _BUILDERS:
        preview = build(f)
        assert preview["reason_code"] == reason
        assert preview["payload_hash"]
        assert find_forbidden_keys(preview) == []
        assert find_raw_router_keys(preview) == []
        assert_router_public_artifact(preview, source="preview.json")
        assert previews.validate_preview(preview)["valid"]


def test_previews_never_contain_destinations_or_tokens() -> None:
    f = _finding()
    banned = ("https://", "http://", "hooks.slack.com", "xoxb-", "ghp_", ".datadoghq.com",
              ".atlassian.net", "api_key=", "bearer ")
    for _, build, _reason in _BUILDERS:
        text = json.dumps(build(f)).lower()
        for token in banned:
            assert token.lower() not in text, token


def test_previews_deterministic() -> None:
    f = _finding()
    for _, build, _reason in _BUILDERS:
        assert build(f)["payload_hash"] == build(f)["payload_hash"]


def test_datadog_alert_type_scales_with_severity() -> None:
    assert previews.preview_datadog(_finding("low"))["alert_type"] == "warning"
    assert previews.preview_datadog(_finding("critical"))["alert_type"] == "error"


def test_validate_and_explain_reject_bad() -> None:
    assert not previews.validate_preview("nope")["valid"]
    assert "Preview" in previews.explain_preview(previews.preview_splunk(_finding()))
