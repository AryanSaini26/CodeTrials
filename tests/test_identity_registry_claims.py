# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 3: agent identity registry + identity claims."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.identity.agents import (
    explain_registry,
    ingest_fixture,
    normalize,
    validate_registry,
)
from codetrials.identity.claims import (
    explain_claims,
    validate_claims,
)
from codetrials.identity.claims import (
    ingest_fixture as claims_ingest,
)
from codetrials.identity.common import find_forbidden_keys

_FIX = Path(__file__).resolve().parents[1] / "fixtures" / "identity"


def _registry() -> dict[str, object]:
    return ingest_fixture(
        json.loads((_FIX / "agents" / "sample-agents.json").read_text(encoding="utf-8")))


def test_registry_ingests_source_free() -> None:
    reg = _registry()
    assert reg["agent_count"] == 3
    assert validate_registry(reg)["valid"] is True
    assert find_forbidden_keys(reg) == []
    blob = json.dumps(reg)
    for leak in ("agent-alpha-001", "sess-a1", "art-1"):
        assert leak not in blob


def test_registry_normalizes_by_category() -> None:
    norm = normalize(_registry())
    assert norm["normalized"] is True
    assert norm["by_agent_category"] == {"claude_code": 1, "codex": 1, "internal": 1}


def test_registry_dedup() -> None:
    reg = ingest_fixture({"agents": [
        {"agent_id": "dup", "agent_category": "claude_code"},
        {"agent_id": "dup", "agent_category": "claude_code"}]})
    assert reg["agent_count"] == 1
    assert reg["duplicate_count"] == 1


def test_registry_privacy_and_bad_enum() -> None:
    reg = _registry()
    result = validate_registry({**reg, "repo_name": "acme/app"})
    assert result["reason_code"] == "IDENTITY_PRIVACY_VIOLATION"
    bad = ingest_fixture({"agents": [{"agent_id": "x", "agent_category": "nope"}]})
    assert bad["agents"][0]["agent_category"] == "unknown"


def test_forbidden_input_dropped() -> None:
    reg = ingest_fixture({"agents": [
        {"agent_id": "x", "email": "a@b.com", "repo_name": "acme/app", "token": "sk-secret"}]})
    assert find_forbidden_keys(reg) == []
    assert "a@b.com" not in json.dumps(reg)


def test_claims_ingest_and_risk_signal() -> None:
    cl = claims_ingest(
        json.loads((_FIX / "claims" / "identity-claims.json").read_text(encoding="utf-8")))
    assert cl["claim_count"] == 2
    assert cl["risk_signal_count"] == 1  # expired + unsigned claim
    assert validate_claims(cl)["valid"] is True
    assert find_forbidden_keys(cl) == []


def test_missing_claims_honest() -> None:
    cl = claims_ingest({"claims": []})
    assert cl["missing"] is True
    assert "risk signal" in explain_claims(cl)


def test_explains() -> None:
    assert "source-free" in explain_registry(_registry()).lower()
