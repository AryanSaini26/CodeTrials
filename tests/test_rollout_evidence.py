# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 3: evidence collection is complete, partial, missing-aware, and aggregate-only."""

from __future__ import annotations

from pathlib import Path

from codetrials.rollout.evidence import (
    collect_evidence,
    collected_from_dict,
    find_forbidden_keys,
)
from tests.rollout_fixtures import load_histories, org_evidence


def test_complete_collection_merges_rows() -> None:
    evidence = org_evidence()
    assert evidence.rows
    assert evidence.confidence in {"low", "medium", "high"}
    assert "agentops" in evidence.missing_sources  # no agentops dir passed


def test_partial_and_missing_sources(tmp_path: Path) -> None:
    pr, _, _ = load_histories()
    evidence = collect_evidence(tmp_path, pr_history=pr)
    assert "release_history" in evidence.missing_sources
    assert "incident_history" in evidence.missing_sources
    assert evidence.rows


def test_malformed_history_is_ignored(tmp_path: Path) -> None:
    evidence = collect_evidence(tmp_path, pr_history={"not_entries": 1})
    assert "pr_history" in evidence.missing_sources


def test_public_evidence_excludes_forbidden() -> None:
    payload = org_evidence().to_dict()
    assert find_forbidden_keys(payload) == []


def test_roundtrip() -> None:
    evidence = org_evidence()
    restored = collected_from_dict(evidence.to_dict())
    assert restored.evidence_id == evidence.evidence_id
    assert len(restored.rows) == len(evidence.rows)


def test_find_forbidden_keys_detects_leak() -> None:
    assert "email" in find_forbidden_keys({"email": "x", "ok": {"repo_name": "y"}})
