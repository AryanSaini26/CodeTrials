# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 8: change evidence bundle."""

from __future__ import annotations

import json

from codetrials.change.common import find_forbidden_keys
from codetrials.change.evidence import build_bundle, explain_bundle, validate_bundle


def _artifacts() -> dict[str, object]:
    return {
        "change-record.json": {"change_hash": "c"},
        "scanner-evidence.json": {"scanner_count": 5},
        "agentic-context.json": {"linked_artifact_hashes": ["p1", "p2", "p3"]},
        "coactive-change-risk.json": {"coactive_changes_present": False},
        "change-policy-decision.json": {"recommendation": "require_human_review"},
    }


def test_full_bundle_builds_and_validates() -> None:
    bundle = build_bundle(_artifacts())
    assert bundle["recommendation"] == "require_human_review"
    assert bundle["linked_proof_hashes"] == ["p1", "p2", "p3"]
    assert bundle["warnings"] == []
    assert validate_bundle(bundle)["valid"] is True
    assert find_forbidden_keys(bundle) == []


def test_partial_bundle_warns() -> None:
    artifacts = _artifacts()
    del artifacts["scanner-evidence.json"]
    del artifacts["coactive-change-risk.json"]
    bundle = build_bundle(artifacts)
    assert "scanner-evidence.json missing" in bundle["warnings"]
    assert validate_bundle(bundle)["valid"] is True  # optional missing -> warning, still valid


def test_missing_required_fails() -> None:
    bundle = build_bundle({"scanner-evidence.json": {}})
    assert bundle["missing_required"]
    assert validate_bundle(bundle)["valid"] is False
    assert bundle["state"] == "change_insufficient_evidence"


def test_tampered_bundle_privacy() -> None:
    bundle = build_bundle(_artifacts())
    tampered = {**bundle, "repo_name": "acme/app"}
    result = validate_bundle(tampered)
    assert result["valid"] is False
    assert result["reason_code"] == "CHANGE_PRIVACY_VIOLATION"


def test_deterministic_hashes() -> None:
    a = build_bundle(_artifacts())["artifact_hash"]
    b = build_bundle(_artifacts())["artifact_hash"]
    assert a == b


def test_explain() -> None:
    assert "recommendation" in explain_bundle(build_bundle(_artifacts()))
    assert find_forbidden_keys(json.loads(json.dumps(build_bundle(_artifacts())))) == []
