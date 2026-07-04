# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phases 30-31: demo fixtures and demo pack."""

from __future__ import annotations

from pathlib import Path

from codetrials.skillchain.demo_fixture import DEMO_SCENARIOS, build_demo_fixture
from codetrials.skillchain.demo_pack import generate_demo_pack


def test_all_demo_fixtures_build() -> None:
    assert len(DEMO_SCENARIOS) == 10
    for scenario in DEMO_SCENARIOS:
        fixture = build_demo_fixture(scenario)
        assert fixture.package.manifest.package_id


def test_demo_pack_layout(tmp_path: Path) -> None:
    out = generate_demo_pack("verified-playbook-registry", tmp_path / "pack")
    assert (out / "README.md").is_file()
    assert (out / "16-skillchain-proof.json").is_file()
    assert (out / "17-skillchain-report.html").is_file()
