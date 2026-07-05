# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 6: capability attestation."""

from __future__ import annotations

from codetrials.gateway.attestation import attest_tool, verify_attestation
from codetrials.gateway.common import find_forbidden_keys
from tests.gateway_fixtures import github, network


def test_valid_attestation() -> None:
    attestation = attest_tool(github())
    result = verify_attestation(attestation)
    assert result["verified"]
    assert find_forbidden_keys(attestation.to_dict()) == []


def test_missing_signature_unattested() -> None:
    attestation = attest_tool(network())
    result = verify_attestation(attestation)
    assert not result["verified"]
    assert "GATEWAY_TOOL_UNATTESTED" in list(result["reason_codes"])  # type: ignore[call-overload]
