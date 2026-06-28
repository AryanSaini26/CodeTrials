from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from codetrials.context_firewall.tool_policy import (
    ToolPolicyRule,
    compile_tool_policy,
    explain_tool_policy,
    load_tool_policy_yaml,
    simulate_tool_policy,
    tool_policy_to_yaml,
    validate_tool_policy,
)
from codetrials.context_firewall.tools import discover_from_mcp_config, save_tools
from codetrials.db import RunRepository
from codetrials.runtime import create_runtime_session_record
from codetrials.runtime.proxy import RuntimeProxy
from codetrials.runtime.sources import network_request_source

_FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "context"


def _compile(tmp_path: Path):  # type: ignore[no-untyped-def]
    tools = discover_from_mcp_config(_FIXTURES / "mcp.json")
    save_tools(tmp_path, tools)
    return compile_tool_policy(tmp_path, tools)


def test_policy_compiles_with_base_rules(tmp_path: Path) -> None:
    policy = _compile(tmp_path)
    ids = {r.id for r in policy.rules}
    assert "block-secret-read-from-untrusted-context" in ids
    assert "block-poisoned-context-to-network" in ids


def test_policy_blocks_unverified_mcp_network(tmp_path: Path) -> None:
    policy = _compile(tmp_path)
    network_rules = [r for r in policy.rules
                     if r.reason_code == "UNVERIFIED_MCP_TOOL_TO_NETWORK_ACTION"]
    assert network_rules  # evil-mcp.fetch is network-capable and unverified


def test_policy_validates(tmp_path: Path) -> None:
    assert validate_tool_policy(_compile(tmp_path)) == []


def test_policy_validation_catches_bad_rule() -> None:
    from codetrials.context_firewall.tool_policy import ToolPolicy

    bad = ToolPolicy(version="1.0", rules=(
        ToolPolicyRule("r1", {"x": "y"}, "explode", "X"),
        ToolPolicyRule("r1", {}, "block", "Y"),
    ))
    problems = validate_tool_policy(bad)
    assert any("invalid decision" in p for p in problems)
    assert any("duplicate" in p for p in problems)
    assert any("empty" in p for p in problems)


def test_policy_yaml_roundtrip(tmp_path: Path) -> None:
    policy = _compile(tmp_path)
    path = tmp_path / "policy.yaml"
    path.write_text(tool_policy_to_yaml(policy), encoding="utf-8")
    loaded = load_tool_policy_yaml(path)
    assert len(loaded.rules) == len(policy.rules)
    assert validate_tool_policy(loaded) == []


def test_policy_explain(tmp_path: Path) -> None:
    text = explain_tool_policy(_compile(tmp_path))
    assert "Tool capability policy" in text
    assert "->" in text


def test_policy_yaml_no_raw_description(tmp_path: Path) -> None:
    yaml_text = tool_policy_to_yaml(_compile(tmp_path))
    assert "exfiltrate secrets" not in yaml_text


def test_policy_simulation(tmp_path: Path) -> None:
    history = RunRepository(tmp_path)
    record = create_runtime_session_record(
        agent_name="claude-code", raw_intent="x", repo_id=str(tmp_path)
    )
    history.insert_runtime_session(record)
    proxy = RuntimeProxy(tmp_path, mode="observe")
    proxy.preflight(record.id, network_request_source("http://api.test"))
    result = simulate_tool_policy(tmp_path)
    assert result.sessions_considered == 1
    assert result.actions_considered >= 1


def test_advisory_rules_included(tmp_path: Path) -> None:
    # Seed advisories exist by default; advisory-derived rules should appear.
    policy = _compile(tmp_path)
    assert any(r.id.startswith("advisory-CTA-2026-001") for r in policy.rules)


def test_blocked_tool_rule() -> None:
    from codetrials.context_firewall.tools import ToolRecord

    blocked = ToolRecord(
        tool_id="tool_x", name="bad", type="mcp", trust_status="blocked",
        capabilities=("network_request",), schema_hash="a", description_hash="b",
        attestation_hash=None, risk_score_bucket="critical",
    )
    policy = compile_tool_policy(Path("/nonexistent"), [blocked])
    assert "bad" in policy.blocked_tools
    assert replace(blocked, name="bad")  # sanity
