# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false, reportOperatorIssue=false
"""Batch 5: Evidence Router OCSF/ECS normalization."""

from __future__ import annotations

from codetrials.evidence_router import finding, normalize
from codetrials.evidence_router.common import find_forbidden_keys
from codetrials.evidence_router.privacy import assert_router_public_artifact, find_raw_router_keys

_CASES = (
    ("control_tower", "risk_drift", "ocsf_detection_finding"),
    ("exposure", "critical_exposure_path", "ocsf_security_finding"),
    ("identity", "stale_authorization", "ocsf_iam_analysis_finding"),
    ("adr", "adr_incident", "ocsf_incident_finding"),
    ("mcp_trust", "untrusted_mcp_tool", "ocsf_application_security_posture"),
    ("change", "proof_failure", "ocsf_security_finding"),
)


def _finding(source: str, category: str) -> dict[str, object]:
    return finding.normalize_finding({
        "source_system_category": source, "finding_category": category,
        "severity_bucket": "high", "proof_status_bucket": "valid"})


def test_ocsf_event_categories_map_correctly() -> None:
    for source, category, expected in _CASES:
        event = normalize.to_ocsf(_finding(source, category))
        assert event["event_schema_category"] == expected
        assert event["payload_hash"]
        assert "codetrials" in event
        result = normalize.validate_event(event, kind="ocsf")
        assert result["valid"], result["errors"]


def test_ecs_event_uses_custom_namespace() -> None:
    for source, category, _ in _CASES:
        event = normalize.to_ecs(_finding(source, category))
        assert event["event_schema_category"] == "ecs_event"
        assert "codetrials" in event
        assert "codetrials" in event["tags"] or "codetrials" in str(event["tags"])
        assert normalize.validate_event(event, kind="ecs")["valid"]


def test_events_are_source_free() -> None:
    for source, category, _ in _CASES:
        for event in (normalize.to_ocsf(_finding(source, category)),
                      normalize.to_ecs(_finding(source, category))):
            assert find_forbidden_keys(event) == []
            assert find_raw_router_keys(event) == []
            assert_router_public_artifact(event, source="event.json")


def test_events_are_deterministic() -> None:
    f = _finding("control_tower", "risk_drift")
    assert normalize.to_ocsf(f)["payload_hash"] == normalize.to_ocsf(f)["payload_hash"]
    assert normalize.to_ecs(f)["payload_hash"] == normalize.to_ecs(f)["payload_hash"]


def test_explain_and_validate_reject_bad() -> None:
    assert "OCSF" in normalize.explain_event(normalize.to_ocsf(_finding("adr", "adr_incident")),
                                             kind="ocsf")
    assert not normalize.validate_event("nope", kind="ocsf")["valid"]
    assert not normalize.validate_event({"event_schema_category": "x"}, kind="ecs")["valid"]
