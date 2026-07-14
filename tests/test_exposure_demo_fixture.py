# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 16: exposure demo fixtures + demo pack."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from codetrials.exposure.common import find_forbidden_keys
from codetrials.exposure.demo_fixture import (
    DEMO_SCENARIOS,
    build_demo_fixture,
    write_demo_pack,
)


def test_default_scenario_builds() -> None:
    fixture = build_demo_fixture("exposure-default")
    assert fixture["proof_valid"] is True
    assert fixture["overall_exposure_bucket"] in ("low", "medium", "high", "critical")
    assert find_forbidden_keys(fixture["artifacts"]) == []


def test_clean_scenario_low_exposure() -> None:
    fixture = build_demo_fixture("clean-low-exposure")
    assert fixture["overall_exposure_bucket"] in ("low", "medium")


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
    written = write_demo_pack(tmp_path / "pack", scenario="exposure-default")
    assert len(written) >= 20
    pack = tmp_path / "pack"
    assert (pack / "README.md").is_file()
    assert (pack / "demo-script-3min.md").is_file()
    assert (pack / "demo-script-10min.md").is_file()
    assert (pack / "screenshot-checklist.md").is_file()
    summary = json.loads((pack / "demo-pack-summary.json").read_text())
    assert summary["proof_valid"] is True
    assert summary["label"] == "local_demo"
    for path in written:
        assert path.exists()


def test_demo_pack_includes_feeds(tmp_path: Path) -> None:
    write_demo_pack(tmp_path / "pack", scenario="exposure-default")
    assert (tmp_path / "pack" / "gateway-exposure-feed.json").is_file()
    assert (tmp_path / "pack" / "identity-exposure-feed.json").is_file()
