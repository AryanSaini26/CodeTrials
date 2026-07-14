# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 4: delegation chain + authorization envelope."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.identity.agents import ingest_fixture as agents_ingest
from codetrials.identity.authorization import (
    build_envelope,
    explain_envelope,
    validate_envelope,
)
from codetrials.identity.common import find_forbidden_keys
from codetrials.identity.delegations import (
    explain_chain,
    ingest_fixture,
    to_dot,
    validate_chain,
)

_FIX = Path(__file__).resolve().parents[1] / "fixtures" / "identity"


def _chain() -> dict[str, object]:
    return ingest_fixture(
        json.loads((_FIX / "delegations" / "sample-delegations.json").read_text(encoding="utf-8")))


def _registry() -> dict[str, object]:
    return agents_ingest(
        json.loads((_FIX / "agents" / "sample-agents.json").read_text(encoding="utf-8")))


def _scopes() -> dict[str, object]:
    return json.loads(
        (_FIX / "authorizations" / "sample-scopes.json").read_text(encoding="utf-8"))


def test_delegation_chain_source_free() -> None:
    chain = _chain()
    assert chain["delegation_count"] == 3
    assert chain["recursive_risk_count"] == 2  # recursive del-b1 + depth-2 del-g1
    assert chain["overbroad_count"] == 1
    assert validate_chain(chain)["valid"] is True
    assert find_forbidden_keys(chain) == []
    blob = json.dumps(chain)
    for leak in ("agent-alpha-001", "del-b1", "agent-beta-002"):
        assert leak not in blob


def test_delegation_recursive_and_overbroad_reasons() -> None:
    chain = _chain()
    beta = next(d for d in chain["delegations"]
                if d["recursive_delegation_bucket"] == "high")
    assert "IDENTITY_RECURSIVE_DELEGATION_RISK" in beta["reason_codes"]
    assert "IDENTITY_DELEGATION_OVERBROAD" in beta["reason_codes"]


def test_delegation_dot_is_source_free() -> None:
    dot = to_dot(_chain())
    assert dot.startswith("digraph delegation_chain")
    for leak in ("agent-alpha-001", "del-b1"):
        assert leak not in dot


def test_delegation_privacy_violation() -> None:
    result = validate_chain({"delegations": [], "repo_name": "acme/app"})
    assert result["reason_code"] == "IDENTITY_PRIVACY_VIOLATION"


def test_envelope_builds_and_validates() -> None:
    env = build_envelope(_registry(), _chain(), scopes=_scopes())
    assert validate_envelope(env)["valid"] is True
    assert env["task_scope_bucket"] == "moderate"
    assert env["time_window_bucket"] == "short"
    assert env["agent_identity_hash"] != "unknown"
    assert env["delegation_hash"] != "unknown"
    assert find_forbidden_keys(env) == []


def test_envelope_missing_identity_fails() -> None:
    env = build_envelope(None, None, scopes=_scopes())
    result = validate_envelope(env)
    assert result["valid"] is False
    assert "agent_identity_hash" in result["unknown_required"]
    assert "delegation_hash" in result["unknown_required"]


def test_envelope_unknown_scopes_default() -> None:
    env = build_envelope(_registry(), _chain(), scopes={"tool_scope": "nonsense"})
    assert env["tool_scope_bucket"] == "unknown"
    assert env["time_window_bucket"] == "unknown"


def test_envelope_links_are_sorted_hashes() -> None:
    env = build_envelope(
        _registry(), _chain(), scopes=_scopes(),
        linked={"change": ["hb", "ha"], "mcp_bom": ["hz"], "gateway": ["hg"]})
    assert env["linked_change_hashes"] == ["ha", "hb"]
    assert env["linked_mcp_bom_hashes"] == ["hz"]


def test_explains() -> None:
    assert "hashes and buckets" in explain_chain(_chain()).lower()
    env = build_envelope(_registry(), _chain(), scopes=_scopes())
    assert "authorization envelope" in explain_envelope(env).lower()
