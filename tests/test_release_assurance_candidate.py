"""Tests for the release candidate model (Phase 4)."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.release_assurance.collect import collect_from_fixture, pr_header
from codetrials.release_assurance.model import (
    build_candidate,
    candidate_from_dict,
    validate_candidate,
)

_FIX = Path(__file__).resolve().parents[1] / "fixtures" / "releases" / "ai-pr-payment-change.json"


def _candidate():
    payload = json.loads(_FIX.read_text(encoding="utf-8"))
    context = collect_from_fixture(_FIX)
    return build_candidate(pr_header(payload), context.context_hash, "repohash")


def test_build_ai_candidate() -> None:
    candidate = _candidate()
    assert candidate.release_candidate_id.startswith("ctrel_")
    assert candidate.change_type == "ai_generated"
    assert candidate.agent_category == "claude"
    assert candidate.evidence_context_hash


def test_candidate_validates() -> None:
    assert validate_candidate(_candidate()) == []


def test_roundtrip() -> None:
    candidate = _candidate()
    assert candidate_from_dict(candidate.to_dict()) == candidate


def test_unknown_change_type_normalized() -> None:
    candidate = build_candidate(
        {"source": "github_pr", "change_type": "wat", "agent_category": "wat"},
        "ctx", "repo",
    )
    assert candidate.change_type == "unknown"
    assert candidate.agent_category == "unknown"


def test_hybrid_change_type() -> None:
    candidate = build_candidate(
        {"source": "manual", "change_type": "hybrid", "agent_category": "cursor"},
        "ctx", "repo",
    )
    assert candidate.change_type == "hybrid"
    assert candidate.source == "manual"


def test_missing_evidence_hash_invalid() -> None:
    candidate = build_candidate({"source": "github_pr", "change_type": "human"}, "", "repo")
    problems = validate_candidate(candidate)
    assert any("evidence_context_hash" in p for p in problems)


def test_candidate_public_safe() -> None:
    blob = json.dumps(_candidate().to_dict())
    for forbidden in ("title", "pr_body", "file_path", "repo_name"):
        assert forbidden not in blob
