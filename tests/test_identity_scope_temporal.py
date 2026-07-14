# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 5: scope risk + temporal validity."""

from __future__ import annotations

from codetrials.identity.common import find_forbidden_keys
from codetrials.identity.scopes import analyze_scope, explain_scope
from codetrials.identity.temporal import check_validity, explain_validity


def _safe_envelope() -> dict[str, object]:
    return {
        "tool_scope_bucket": "read_only",
        "mcp_scope_bucket": "read_only",
        "github_scope_bucket": "read_only",
        "ci_scope_bucket": "read_only",
        "credential_scope_bucket": "read_only",
        "data_scope_bucket": "read_only",
        "time_window_bucket": "short",
        "approval_status_bucket": "approved",
    }


def _risky_envelope() -> dict[str, object]:
    return {
        "tool_scope_bucket": "broad",
        "mcp_scope_bucket": "admin_like",
        "github_scope_bucket": "broad",
        "ci_scope_bucket": "read_only",
        "credential_scope_bucket": "admin_like",
        "data_scope_bucket": "broad",
        "time_window_bucket": "unbounded",
        "approval_status_bucket": "missing",
    }


def test_safe_scope_low_risk() -> None:
    result = analyze_scope(_safe_envelope())
    assert result["finding_count"] == 0
    assert result["worst_risk_bucket"] == "low"
    assert result["state"] == "identity_warn"
    assert find_forbidden_keys(result) == []


def test_risky_scope_flags_categories() -> None:
    result = analyze_scope(_risky_envelope())
    cats = {f["category"] for f in result["findings"]}
    assert "overbroad_tool_scope" in cats
    assert "overbroad_mcp_scope" in cats
    assert "overbroad_credential_scope" in cats
    assert "secret_adjacent_scope" in cats
    assert "network_access_without_boundary" in cats
    assert result["worst_risk_bucket"] == "critical"
    assert result["state"] == "identity_requires_approval"


def test_scope_findings_sorted_by_risk() -> None:
    findings = analyze_scope(_risky_envelope())["findings"]
    from codetrials.identity.reasons import risk_rank
    ranks = [risk_rank(f["risk_bucket"]) for f in findings]
    assert ranks == sorted(ranks, reverse=True)


def test_valid_authorization() -> None:
    report = check_validity(
        _safe_envelope(),
        {"agents": [{"last_seen_bucket": "fresh", "persistence_bucket": "session"}]},
        {"delegations": [{"delegator_category": "human_owner",
                          "approval_status_bucket": "approved"}]})
    assert report["validity_bucket"] == "valid"
    assert report["expired"] is False
    assert report["orphaned"] is False
    assert find_forbidden_keys(report) == []


def test_expired_and_orphaned() -> None:
    report = check_validity(
        {"time_window_bucket": "unbounded", "approval_status_bucket": "revoked"},
        {"agents": [{"last_seen_bucket": "stale", "persistence_bucket": "persistent"}]},
        {"delegations": [{"delegator_category": "unknown",
                          "approval_status_bucket": "missing"}]})
    assert report["expired"] is True
    assert report["stale"] is True
    assert report["orphaned"] is True
    assert "IDENTITY_AUTH_EXPIRED" in report["reason_codes"]
    assert "IDENTITY_AGENT_ORPHANED" in report["reason_codes"]
    assert report["state"] == "identity_block"


def test_explains() -> None:
    assert "scope risk" in explain_scope(analyze_scope(_safe_envelope())).lower()
    assert "temporal validity" in explain_validity(
        check_validity(_safe_envelope(), None, None)).lower()
