# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 14: identity demo fixtures + demo pack."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from codetrials.identity.common import find_forbidden_keys
from codetrials.identity.demo_fixture import (
    DEMO_SCENARIOS,
    build_demo_fixture,
    write_demo_pack,
)


def test_clean_scenario_authorized() -> None:
    fixture = build_demo_fixture("clean-authorized")
    assert fixture["recommendation"] == "allow_with_evidence"
    assert fixture["proof_valid"] is True
    assert fixture["check_conclusion"] == "success"
    assert find_forbidden_keys(fixture["artifacts"]) == []


def test_overbroad_credential_blocks() -> None:
    fixture = build_demo_fixture("overbroad-credential-block")
    assert fixture["recommendation"] == "deny_until_fixed"
    assert fixture["check_conclusion"] == "failure"


def test_recursive_delegation_review() -> None:
    fixture = build_demo_fixture("recursive-delegation-review")
    assert fixture["recommendation"] == "require_human_approval"


def test_orphaned_agent_revoke() -> None:
    fixture = build_demo_fixture("orphaned-agent-revoke")
    assert fixture["recommendation"] == "revoke_or_rotate"


def test_insufficient_evidence() -> None:
    fixture = build_demo_fixture("insufficient-evidence")
    assert fixture["recommendation"] == "insufficient_evidence"


def test_proof_tamper_detected() -> None:
    fixture = build_demo_fixture("proof-tamper")
    assert fixture["proof_valid"] is False


def test_unknown_scenario_raises() -> None:
    with pytest.raises(ValueError, match="unknown demo scenario"):
        build_demo_fixture("nope")


def test_all_scenarios_source_free() -> None:
    for scenario in DEMO_SCENARIOS:
        fixture = build_demo_fixture(scenario)
        assert find_forbidden_keys(fixture["artifacts"]) == []
        blob = json.dumps(fixture["proof"])
        for banned in ("fortune 500", "trusted by", "guaranteed compliance"):
            assert banned not in blob.lower()


def test_write_demo_pack(tmp_path: Path) -> None:
    written = write_demo_pack(tmp_path / "pack", scenario="clean-authorized")
    assert len(written) >= 10
    summary = json.loads((tmp_path / "pack" / "demo-pack-summary.json").read_text())
    assert summary["recommendation"] == "allow_with_evidence"
    assert summary["proof_valid"] is True
    for path in written:
        assert path.exists()
