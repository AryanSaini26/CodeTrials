# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 10: identity feeds into existing systems."""

from __future__ import annotations

from codetrials.identity.common import find_forbidden_keys
from codetrials.identity.feeds import (
    FEED_FILENAMES,
    build_feed,
    explain_feed,
    feed_filename,
    validate_feed,
)
from codetrials.identity.reasons import FEED_TARGETS

_POLICY = {
    "agent_identity_hash": "h_agent",
    "recommendation": "allow_with_evidence",
    "decision_state": "identity_trusted",
    "overall_risk_bucket": "low",
    "artifact_hash": "h_policy",
}
_ENV = {"authorization_envelope_hash": "h_env", "agent_identity_hash": "h_agent"}
_PROOF = {"proof_status": "identity_proof_valid", "artifact_hash": "h_proof"}


def test_gateway_feed_source_free() -> None:
    feed = build_feed(
        "gateway", policy=_POLICY, envelope=_ENV, proof=_PROOF,
        scope={"worst_risk_bucket": "low"}, temporal={"validity_bucket": "valid"})
    assert feed["feed_target"] == "gateway"
    assert feed["recommendation_bucket"] == "allow_with_evidence"
    assert feed["proof_status_bucket"] == "identity_proof_valid"
    assert feed["evidence_freshness_bucket"] == "fresh"
    assert find_forbidden_keys(feed) == []


def test_all_targets_build() -> None:
    for target in FEED_TARGETS:
        feed = build_feed(target, policy=_POLICY, envelope=_ENV)
        assert feed["feed_target"] == target
        assert validate_feed(feed)["valid"] is True


def test_unknown_target_defaults_to_gateway() -> None:
    feed = build_feed("nonsense", policy=_POLICY, envelope=_ENV)
    assert feed["feed_target"] == "gateway"


def test_missing_evidence_freshness() -> None:
    feed = build_feed("change", policy=None, envelope=None)
    assert feed["evidence_freshness_bucket"] == "missing"
    assert "IDENTITY_POLICY_INSUFFICIENT_EVIDENCE" in feed["reason_codes"]


def test_feed_filenames_cover_all_targets() -> None:
    for target in FEED_TARGETS:
        assert target in FEED_FILENAMES
    assert feed_filename("live") == "live-identity-feed.json"


def test_validate_rejects_forbidden() -> None:
    feed = build_feed("trust", policy=_POLICY, envelope=_ENV)
    result = validate_feed({**feed, "repo_name": "acme/app"})
    assert result["reason_code"] == "IDENTITY_PRIVACY_VIOLATION"


def test_explain() -> None:
    feed = build_feed("adr", policy=_POLICY, envelope=_ENV)
    assert "never grants or revokes real access" in explain_feed(feed).lower()
