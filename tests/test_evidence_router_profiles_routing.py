# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false
"""Batch 4: Evidence Router capability registry and routing decisions."""

from __future__ import annotations

from codetrials.evidence_router import finding, profiles, routing
from codetrials.evidence_router.common import find_forbidden_keys
from codetrials.evidence_router.privacy import find_raw_router_keys
from codetrials.evidence_router.reasons import DESTINATION_PROFILES


def test_all_profiles_validate_env_names_only() -> None:
    assert set(profiles.list_profiles()) == set(DESTINATION_PROFILES)
    for name in DESTINATION_PROFILES:
        result = profiles.validate_profile(name)
        assert result["valid"], (name, result["errors"])
        public = profiles.show_profile(name)
        assert public is not None
        assert find_raw_router_keys(public) == []
        for env_name in result["required_secret_env_names"]:
            assert "=" not in env_name and "://" not in env_name


def test_registry_export_is_source_free() -> None:
    registry = profiles.export_registry()
    assert registry["profile_count"] == len(DESTINATION_PROFILES)
    assert find_forbidden_keys(registry) == []
    assert find_raw_router_keys(registry) == []


def test_unknown_profile_rejected() -> None:
    assert profiles.show_profile("nope") is None
    assert not profiles.validate_profile("nope")["valid"]


def _finding(**over: object) -> dict[str, object]:
    base: dict[str, object] = {
        "source_system_category": "control_tower", "finding_category": "risk_drift",
        "severity_bucket": "critical", "proof_status_bucket": "valid"}
    base.update(over)
    return finding.normalize_finding(base)


def test_route_ready_for_critical_with_evidence() -> None:
    ev = {"coverage_bucket": "high", "routing_evidence_hash": "eh"}
    decision = routing.decide_route(_finding(), "slack-security", evidence=ev)
    assert decision["route_state"] == "route_ready"
    assert decision["routing_policy"] == "critical_to_security_alert"
    assert routing.validate_decision(decision)["valid"]
    assert find_forbidden_keys(decision) == []


def test_route_suppressed_low_severity() -> None:
    ev = {"coverage_bucket": "high", "routing_evidence_hash": "eh"}
    decision = routing.decide_route(
        _finding(severity_bucket="low"), "slack-security", evidence=ev)
    assert decision["route_state"] == "route_suppressed"


def test_route_requires_review_on_proof_failure() -> None:
    ev = {"coverage_bucket": "high", "routing_evidence_hash": "eh"}
    decision = routing.decide_route(
        _finding(finding_category="proof_failure", proof_status_bucket="invalid"),
        "jira-engineering", evidence=ev)
    assert decision["route_state"] == "route_requires_review"
    assert decision["routing_policy"] == "proof_failure_to_security_review"


def test_route_blocked_by_privacy_overrides_all() -> None:
    ev = {"coverage_bucket": "high", "routing_evidence_hash": "eh"}
    decision = routing.decide_route(
        _finding(), "slack-security", evidence=ev, privacy_status="failed")
    assert decision["route_state"] == "route_blocked_by_privacy"
    assert decision["reason_code"] == "ROUTER_PRIVACY_VIOLATION"


def test_route_insufficient_evidence_when_missing() -> None:
    decision = routing.decide_route(_finding(), "slack-security", evidence=None)
    assert decision["route_state"] == "route_requires_review"
    suppressed = routing.decide_route(
        _finding(), "slack-security", evidence={"coverage_bucket": "none"})
    assert suppressed["route_state"] == "route_suppressed"
    bad_profile = routing.decide_route(
        _finding(), "not-a-profile", evidence={"coverage_bucket": "high"})
    assert bad_profile["route_state"] == "route_insufficient_evidence"
