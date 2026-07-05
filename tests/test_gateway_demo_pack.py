# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phases 30-31: demo fixtures and demo pack."""

from __future__ import annotations

from pathlib import Path

from codetrials.gateway.demo_fixture import DEMO_SCENARIOS, build_demo_fixture
from codetrials.gateway.demo_pack import generate_demo_pack


def test_all_demo_fixtures_build() -> None:
    assert len(DEMO_SCENARIOS) == 10
    for scenario in DEMO_SCENARIOS:
        fixture = build_demo_fixture(scenario)
        assert fixture.artifacts.decision


def test_demo_pack_layout(tmp_path: Path) -> None:
    out = generate_demo_pack("blocked-secret-exfiltration", tmp_path / "pack")
    assert (out / "README.md").is_file()
    assert (out / "17-gateway-proof.json").is_file()
    assert (out / "18-gateway-report.html").is_file()
