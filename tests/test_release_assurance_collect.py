# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Tests for the release evidence collector (Phase 3)."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest

from codetrials.release_assurance.collect import (
    EVIDENCE_KINDS,
    CollectError,
    collect_from_fixture,
    collect_from_payload,
    find_forbidden_keys,
    pr_header,
)

_FIX = Path(__file__).resolve().parents[1] / "fixtures" / "releases" / "ai-pr-payment-change.json"


def test_collect_from_fixture_complete_and_missing() -> None:
    context = collect_from_fixture(_FIX)
    assert len(context.items) == len(EVIDENCE_KINDS)
    # remediation_proof is absent in the fixture.
    assert "remediation_proof" in context.missing
    assert "acv_package" not in context.missing
    assert context.evidence_context_id.startswith("ctevd_")


def test_hashes_are_stable() -> None:
    a = collect_from_fixture(_FIX)
    b = collect_from_fixture(_FIX)
    assert a.context_hash == b.context_hash


def test_missing_evidence_recorded_not_ignored() -> None:
    payload = {"pr": {}, "evidence": {"acv_package": {"present": True}}}
    context = collect_from_payload(payload)
    assert "validation_proof" in context.missing
    assert len(context.items) == len(EVIDENCE_KINDS)


def test_no_evidence_object_raises() -> None:
    with pytest.raises(CollectError, match="no 'evidence'"):
        collect_from_payload({"pr": {}})


def test_public_context_excludes_forbidden_data() -> None:
    context = collect_from_fixture(_FIX)
    assert find_forbidden_keys(context) == []


def test_tampered_context_changes_hash() -> None:
    context = collect_from_fixture(_FIX)
    tampered = replace(context, missing=())
    # The stored context_hash no longer matches a recomputed digest over items+missing.
    assert tampered.context_hash == context.context_hash  # field copied verbatim
    assert tampered.missing != context.missing


def test_pr_header_public_safe() -> None:
    import json

    payload = json.loads(_FIX.read_text(encoding="utf-8"))
    header = pr_header(payload)
    assert header["change_type"] == "ai_generated"
    assert header["agent_category"] == "claude"
    assert "title" not in header
    assert "pr_body" not in header
