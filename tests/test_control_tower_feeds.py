# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 11: Control Tower feeds into existing systems."""

from __future__ import annotations

from codetrials.control_tower.common import find_forbidden_keys
from codetrials.control_tower.feeds import (
    FEED_FILENAMES,
    build_feed,
    explain_feed,
    feed_filename,
    validate_feed,
)
from codetrials.control_tower.reasons import FEED_TARGETS

_SNAP = {"snapshot_hash": "h", "evidence_freshness_bucket": "fresh", "artifact_hash": "h_snap"}
_DRIFT = {"worst_drift_severity_bucket": "critical"}
_SLO = {"breached_count": 2}
_PROOF = {"proof_status": "control_tower_proof_valid", "artifact_hash": "h_proof"}
_MOB = {"actions": [{"mobilization_category": "require_proof_before_merge"}]}


def test_trust_feed_source_free() -> None:
    feed = build_feed(
        "trust", snapshot=_SNAP, drift=_DRIFT, slo=_SLO, proof=_PROOF, mobilization=_MOB,
        controls={"failing_count": 1}, triage={"top_priority_bucket": "critical"})
    assert feed["feed_target"] == "trust"
    assert feed["drift_severity_bucket"] == "critical"
    assert feed["slo_breach_bucket"] == "few"
    assert feed["mobilization_category"] == "require_proof_before_merge"
    assert feed["evidence_freshness_bucket"] == "fresh"
    assert find_forbidden_keys(feed) == []


def test_all_targets_build() -> None:
    for target in FEED_TARGETS:
        feed = build_feed(target, snapshot=_SNAP, drift=_DRIFT)
        assert feed["feed_target"] == target
        assert validate_feed(feed)["valid"] is True


def test_unknown_target_defaults_to_trust() -> None:
    assert build_feed("nope", snapshot=_SNAP, drift=_DRIFT)["feed_target"] == "trust"


def test_missing_evidence_freshness() -> None:
    feed = build_feed("adr", snapshot=None, drift=None)
    assert feed["evidence_freshness_bucket"] == "missing"
    assert "CONTROL_TOWER_SNAPSHOT_INVALID" in feed["reason_codes"]


def test_feed_filenames_cover_targets() -> None:
    for target in FEED_TARGETS:
        assert target in FEED_FILENAMES
    assert feed_filename("exposure") == "exposure-control-tower-feed.json"


def test_validate_rejects_forbidden() -> None:
    feed = build_feed("live", snapshot=_SNAP, drift=_DRIFT)
    result = validate_feed({**feed, "repo_name": "acme/app"})
    assert result["reason_code"] == "CONTROL_TOWER_PRIVACY_VIOLATION"


def test_explain_never_exports() -> None:
    feed = build_feed("launch", snapshot=_SNAP, drift=_DRIFT)
    assert "never exports, opens tickets, or remediates" in explain_feed(feed).lower()
