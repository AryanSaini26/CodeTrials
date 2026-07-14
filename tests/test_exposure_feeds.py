# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 12: exposure feeds into existing systems."""

from __future__ import annotations

from codetrials.exposure.common import find_forbidden_keys
from codetrials.exposure.feeds import (
    FEED_FILENAMES,
    build_feed,
    explain_feed,
    feed_filename,
    validate_feed,
)
from codetrials.exposure.reasons import FEED_TARGETS

_GRAPH = {"exposure_graph_hash": "h_graph"}
_SCORECARD = {"overall_exposure_bucket": "high", "artifact_hash": "h_score"}
_BLAST = {"blast_radius_bucket": "high"}
_PROOF = {"proof_status": "exposure_proof_valid", "artifact_hash": "h_proof"}
_CHOKE = {"top_choke_point_category": "require_mcp_auth"}
_REM = {"actions": [{"remediation_category": "require_mcp_auth"}]}


def test_gateway_feed_source_free() -> None:
    feed = build_feed(
        "gateway", graph=_GRAPH, scorecard=_SCORECARD, blast_radius=_BLAST, proof=_PROOF,
        chokepoints=_CHOKE, remediation=_REM)
    assert feed["feed_target"] == "gateway"
    assert feed["overall_exposure_bucket"] == "high"
    assert feed["blast_radius_bucket"] == "high"
    assert feed["choke_point_category"] == "require_mcp_auth"
    assert feed["remediation_category"] == "require_mcp_auth"
    assert feed["evidence_freshness_bucket"] == "fresh"
    assert find_forbidden_keys(feed) == []


def test_all_targets_build() -> None:
    for target in FEED_TARGETS:
        feed = build_feed(target, graph=_GRAPH, scorecard=_SCORECARD)
        assert feed["feed_target"] == target
        assert validate_feed(feed)["valid"] is True


def test_unknown_target_defaults_to_gateway() -> None:
    feed = build_feed("nonsense", graph=_GRAPH, scorecard=_SCORECARD)
    assert feed["feed_target"] == "gateway"


def test_missing_evidence_freshness() -> None:
    feed = build_feed("change", graph=None, scorecard=None)
    assert feed["evidence_freshness_bucket"] == "missing"
    assert "EXPOSURE_GRAPH_SOURCE_MISSING" in feed["reason_codes"]


def test_feed_filenames_cover_all_targets() -> None:
    for target in FEED_TARGETS:
        assert target in FEED_FILENAMES
    assert feed_filename("identity") == "identity-exposure-feed.json"


def test_validate_rejects_forbidden() -> None:
    feed = build_feed("trust", graph=_GRAPH, scorecard=_SCORECARD)
    result = validate_feed({**feed, "repo_name": "acme/app"})
    assert result["reason_code"] == "EXPOSURE_PRIVACY_VIOLATION"


def test_explain_says_never_remediates() -> None:
    feed = build_feed("adr", graph=_GRAPH, scorecard=_SCORECARD)
    assert "never grants, revokes, blocks, or remediates" in explain_feed(feed).lower()
