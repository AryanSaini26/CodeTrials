# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 3: canonical telemetry schema + privacy policy engine."""

from __future__ import annotations

from codetrials.sensor.common import find_forbidden_keys
from codetrials.sensor.privacy import check_privacy, default_policy, validate_policy
from codetrials.sensor.reasons import PRIVACY_PROFILES
from codetrials.sensor.schema import (
    REQUIRED_FIELDS,
    export_schema,
    explain_schema,
    validate_event,
    validate_schema,
)


def _event(**overrides: object) -> dict[str, object]:
    base: dict[str, object] = {
        "event_id": "ctevt_1",
        "schema_version": "1.0",
        "trace_id": "cttrace_1",
        "session_hash": "abc",
        "source_system": "mcp",
        "event_category": "mcp_tool_call",
        "agent_category": "claude_code",
        "agent_identity_hash": "def",
        "tool_category": "network",
        "server_category": "remote",
        "permission_category": "network_access",
        "credential_scope_category": "read_only",
        "data_labels": ["repo_internal"],
        "decision_category": "allow",
        "risk_bucket": "low",
        "artifact_hash": "ghi",
        "created_at": "2026-07-08T00:00:00Z",
    }
    base.update(overrides)
    return base


def test_schema_export_and_validate() -> None:
    schema = export_schema()
    ok, errors = validate_schema(schema)
    assert ok, errors
    assert set(schema["required"]) == set(REQUIRED_FIELDS)
    assert "valid" in explain_schema(schema)
    assert find_forbidden_keys(schema) == []


def test_schema_rejects_bad_document() -> None:
    ok, errors = validate_schema({"schema": "wrong"})
    assert not ok
    assert errors


def test_event_valid_invalid_missing_unknown() -> None:
    assert validate_event(_event())["valid"] is True
    missing = validate_event({k: v for k, v in _event().items() if k != "risk_bucket"})
    assert missing["missing"] == ["risk_bucket"]
    assert not missing["valid"]
    bad = validate_event(_event(risk_bucket="enormous"))
    assert "risk_bucket" in bad["invalid"]
    unknown = validate_event(_event(surprise="x"))
    assert unknown["unknown"] == ["surprise"]
    bad_label = validate_event(_event(data_labels=["raw_source"]))
    assert "data_labels" in bad_label["invalid"]


def test_privacy_profiles_generate_and_validate() -> None:
    for profile in PRIVACY_PROFILES:
        policy = default_policy(profile)
        ok, errors = validate_policy(policy)
        assert ok, (profile, errors)
    assert not validate_policy("not: [valid")[0]


def test_privacy_accepts_source_free_event() -> None:
    policy = default_policy("source_free")
    result = check_privacy([_event()], policy)
    assert result["accepted"] == 1
    assert result["rejected_count"] == 0
    assert result["state"] == "sensor_privacy_policy_ready"
    assert find_forbidden_keys(result) == []


def test_privacy_rejects_forbidden_content() -> None:
    policy = default_policy("source_free")
    rejected = check_privacy(
        [
            _event(prompt="write me a function"),
            _event(note="contact me at dev@internal.example-corp.io"),
            _event(blob="sk-abcdefghijklmnop0123456789"),
        ],
        policy,
    )
    assert rejected["rejected_count"] == 3
    for entry in rejected["rejected"]:
        assert entry["reason_code"] == "SENSOR_EVENT_REJECTED_PRIVACY"
        assert entry["violations"]
    # The report itself must be public-safe: only category names, never raw values.
    assert find_forbidden_keys(rejected) == []


def test_privacy_rejects_non_mapping() -> None:
    result = check_privacy(["not an object"], default_policy())
    assert result["rejected_count"] == 1
    assert result["rejected"][0]["violations"] == ["not_a_mapping"]


def test_internal_demo_still_rejects_secrets() -> None:
    policy = default_policy("internal_demo")
    result = check_privacy([_event(secret="value")], policy)
    assert result["rejected_count"] == 1
