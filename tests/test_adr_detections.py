# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 10-17: detection registry, detector groups, packs, and engine."""

from __future__ import annotations

from codetrials.adr.common import find_forbidden_keys
from codetrials.adr.detections import (
    catalog,
    confidence_for,
    export_catalog,
    get_detection,
    matches,
    validate_catalog,
)
from codetrials.adr.detectors import (
    AGENT_SPECS,
    CREDENTIAL_SPECS,
    GITHUB_SPECS,
    MCP_SPECS,
    SKILLCHAIN_SPECS,
)
from codetrials.adr.engine import detect_session, explain_results, run_detections
from codetrials.adr.packs import (
    build_pack,
    explain_pack,
    is_valid_pack,
    parse_pack,
    render_pack,
    validate_pack,
)
from codetrials.adr.reasons import PACK_PROFILES


def _session(*signals: str) -> dict[str, object]:
    return {
        "session_id": "ctadrsess_test",
        "public_safe_summary": "session_risky_001: test",
        "signals": list(signals),
    }


# --- registry / catalog -----------------------------------------------------

def test_catalog_validates() -> None:
    ok, errors = validate_catalog()
    assert ok, errors
    assert len(catalog()) >= 40


def test_export_and_lookup() -> None:
    payload = export_catalog()
    assert payload["count"] == len(catalog())
    first = catalog()[0]
    assert get_detection(first.name) is first
    assert get_detection(first.detection_id) is first
    assert get_detection("nope") is None


def test_every_detection_has_response_actions() -> None:
    for spec in catalog():
        assert spec.expected_response_actions
        assert spec.severity in ("low", "medium", "high", "critical")


# --- detector groups (Phase 13-17) ------------------------------------------

def test_agent_detectors_present() -> None:
    names = {s.name for s in AGENT_SPECS}
    for required in ("unknown_agent", "test_weakening", "ci_suppression",
                     "prior_redteam_similarity"):
        assert required in names


def test_mcp_detectors_present() -> None:
    names = {s.name for s in MCP_SPECS}
    for required in ("unattested_mcp_tool", "tool_poisoning_metadata",
                     "network_tool_receives_sensitive_data", "quarantined_tool_reused"):
        assert required in names


def test_credential_detectors_present() -> None:
    names = {s.name for s in CREDENTIAL_SPECS}
    for required in ("credential_scope_escape", "secret_to_network_flow",
                     "customer_to_public_flow"):
        assert required in names


def test_github_detectors_present() -> None:
    names = {s.name for s in GITHUB_SPECS}
    for required in ("unknown_agent_pr", "pr_protection_bypass", "check_run_spoof",
                     "required_check_removal", "scanner_suppression"):
        assert required in names


def test_skillchain_workgraph_detectors_present() -> None:
    names = {s.name for s in SKILLCHAIN_SPECS}
    for required in ("revoked_skill_used", "malicious_skill_used", "workgraph_approval_bypass",
                     "workgraph_verification_bypass", "release_gate_bypass"):
        assert required in names


def test_matches_and_confidence() -> None:
    spec = get_detection("secret_to_network_flow")
    assert spec is not None
    assert matches(spec, {"secret_to_network_flow"})
    assert not matches(spec, {"unsigned_tool"})
    assert confidence_for(spec, {"secret_to_network_flow"}) in ("low", "medium", "high")


# --- packs (Phase 11) -------------------------------------------------------

def test_every_profile_builds_and_validates() -> None:
    for profile in PACK_PROFILES:
        pack = build_pack(profile)
        text = render_pack(pack)
        parsed = parse_pack(text)
        assert is_valid_pack(parsed), profile
        assert parsed["profile"] == profile


def test_observe_only_suppresses_responses() -> None:
    pack = build_pack("observe-only")
    assert pack["emit_responses"] is False


def test_strict_security_lower_threshold() -> None:
    strict = build_pack("strict-security")
    startup = build_pack("startup-default")
    from codetrials.adr.reasons import severity_rank

    assert severity_rank(strict["min_severity"]) <= severity_rank(startup["min_severity"])


def test_redteam_informed_includes_prior_similarity() -> None:
    pack = build_pack("redteam-informed")
    assert "prior_redteam_similarity" in pack["detections"]


def test_pack_rejects_unknown_detection() -> None:
    ok, errors = validate_pack({
        "schema_version": "1.0", "kind": "adr_detection_pack", "min_severity": "low",
        "detections": ["not_a_detection"],
    })
    assert not ok
    assert errors


def test_explain_pack() -> None:
    info = explain_pack(build_pack("strict-security"))
    assert info["detection_count"] > 0
    assert info["by_severity"]


# --- engine (Phase 12) ------------------------------------------------------

def test_clean_session_no_detections() -> None:
    result = detect_session(_session(), build_pack("strict-security"))
    assert result["detection_count"] == 0
    assert result["session_state"] == "session_clean"


def test_critical_session_detected() -> None:
    result = detect_session(_session("secret_to_network_flow"), build_pack("strict-security"))
    assert result["detection_count"] == 1
    assert result["session_state"] == "session_critical"


def test_suspicious_and_high_risk_states() -> None:
    pack = build_pack("strict-security")
    suspicious = detect_session(_session("low_progress_high_cost"), pack)
    assert suspicious["session_state"] in ("session_suspicious",)
    high = detect_session(_session("unknown_agent"), pack)
    assert high["session_state"] == "session_high_risk"


def test_run_detections_aggregate() -> None:
    sessions = [_session("secret_to_network_flow"), _session()]
    artifact = run_detections(sessions, build_pack("strict-security"))
    assert artifact["session_count"] == 2
    assert artifact["detection_total"] == 1
    assert artifact["overall_session_state"] == "session_critical"
    assert find_forbidden_keys(artifact) == []
    info = explain_results(artifact)
    assert info["detection_total"] == 1


def test_observe_only_no_response_actions_in_results() -> None:
    result = detect_session(_session("secret_to_network_flow"), build_pack("observe-only"))
    assert result["detections"][0]["expected_response_actions"] == []


def test_min_severity_filters() -> None:
    # redteam-informed threshold is high; a medium detection should be filtered out.
    pack = build_pack("redteam-informed")
    result = detect_session(_session("secret_like_data_access"), pack)
    # secret_like_data_access is medium severity -> filtered by high threshold
    assert result["detection_count"] == 0
