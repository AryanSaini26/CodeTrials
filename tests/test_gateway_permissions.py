# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 7: permission inference."""

from __future__ import annotations

from codetrials.gateway.common import find_forbidden_keys
from codetrials.gateway.permissions import infer_permissions, verify_permissions
from tests.gateway_fixtures import github, network


def test_infer_low_risk() -> None:
    manifest = infer_permissions(github())
    assert manifest.highest_risk_bucket in {"low", "medium"}
    assert find_forbidden_keys(manifest.to_dict()) == []


def test_network_requires_approval() -> None:
    manifest = infer_permissions(network())
    assert manifest.requires_approval
    assert "GATEWAY_UNSAFE_PERMISSION" in manifest.reason_codes


def test_verify_matches_declared() -> None:
    tool = github()
    assert verify_permissions(tool, infer_permissions(tool))["verified"]
