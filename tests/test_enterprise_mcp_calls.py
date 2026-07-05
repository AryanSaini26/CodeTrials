# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 9: MCP call evaluation adapter."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.enterprise.common import find_forbidden_keys
from codetrials.enterprise.mcp_calls import evaluate_mcp_call

_CALLS = (Path(__file__).resolve().parents[1] / "fixtures/enterprise/mcp/calls")


def _fixture(name: str) -> dict[str, object]:
    return json.loads((_CALLS / name).read_text(encoding="utf-8"))


def test_safe_call_allowed() -> None:
    decision = evaluate_mcp_call(_fixture("safe-tool-call.json"))
    assert decision["decision"] == "gateway_allow"
    assert decision["tool_category"] == "github"


def test_secret_network_call_blocked() -> None:
    decision = evaluate_mcp_call(_fixture("secret-network-call.json"))
    assert decision["decision"] == "gateway_dataflow_blocked"
    assert "GATEWAY_SECRET_TO_NETWORK_BLOCKED" in decision["reason_codes"]


def test_missing_attestation_requires_approval_or_block() -> None:
    decision = evaluate_mcp_call(_fixture("missing-attestation-call.json"))
    assert decision["decision"] in {"gateway_attestation_required", "gateway_require_approval",
                                    "gateway_block"}
    assert decision["attestation_valid"] is False


def test_decisions_are_privacy_safe() -> None:
    for name in ("safe-tool-call.json", "secret-network-call.json",
                 "missing-attestation-call.json"):
        assert find_forbidden_keys(evaluate_mcp_call(_fixture(name))) == []
