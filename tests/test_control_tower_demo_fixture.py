# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 15: Control Tower demo fixtures + demo pack."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from codetrials.control_tower.common import find_forbidden_keys
from codetrials.control_tower.demo_fixture import (
    DEMO_SCENARIOS,
    build_demo_fixture,
    write_demo_pack,
)


def test_default_scenario_builds() -> None:
    fixture = build_demo_fixture("control-tower-default")
    assert fixture["proof_valid"] is True
    assert fixture["worst_drift_severity_bucket"] in ("none", "low", "medium", "high", "critical")
    assert find_forbidden_keys(fixture["artifacts"]) == []


def test_critical_drift_scenario() -> None:
    fixture = build_demo_fixture("critical-drift")
    assert fixture["worst_drift_severity_bucket"] == "critical"
    assert fixture["top_priority_bucket"] == "critical"


def test_healthy_scenario() -> None:
    fixture = build_demo_fixture("healthy")
    assert fixture["worst_drift_severity_bucket"] == "none"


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
    written = write_demo_pack(tmp_path / "pack", scenario="control-tower-default")
    assert len(written) >= 25
    pack = tmp_path / "pack"
    for name in ("README.md", "demo-script-3min.md", "demo-script-10min.md",
                 "screenshot-checklist.md", "weekly-agentic-risk-digest.html",
                 "control-tower-proof.json"):
        assert (pack / name).is_file(), name
    summary = json.loads((pack / "demo-pack-summary.json").read_text())
    assert summary["proof_valid"] is True
    assert summary["label"] == "local_demo"


def test_demo_pack_includes_feeds(tmp_path: Path) -> None:
    write_demo_pack(tmp_path / "pack", scenario="control-tower-default")
    assert (tmp_path / "pack" / "trust-control-tower-feed.json").is_file()
    assert (tmp_path / "pack" / "exposure-control-tower-feed.json").is_file()
