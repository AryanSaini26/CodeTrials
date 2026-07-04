# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 4: rollout scope inference, hashing, and validation."""

from __future__ import annotations

from dataclasses import replace

from codetrials.rollout.scope import infer_scope, scope_from_dict, validate_scope
from tests.rollout_fixtures import empty_evidence, org_evidence


def test_infer_scope_buckets_teams_and_repos() -> None:
    scope = infer_scope(org_evidence(), org_ref_hash="abc123")
    assert scope.scope_id.startswith("ctscope_")
    assert scope.privacy_mode == "aggregate_only"
    assert scope.team_buckets and scope.repo_buckets
    assert validate_scope(scope) == []


def test_roundtrip_and_validation_errors() -> None:
    scope = infer_scope(org_evidence(), org_ref_hash="abc123")
    assert scope_from_dict(scope.to_dict()).team_buckets == scope.team_buckets
    bad = replace(scope, privacy_mode="raw", org_ref_hash="")
    assert validate_scope(bad)


def test_unknown_scope_from_empty_evidence() -> None:
    scope = infer_scope(empty_evidence(), org_ref_hash="abc123")
    assert scope.team_buckets == ("unknown",)
