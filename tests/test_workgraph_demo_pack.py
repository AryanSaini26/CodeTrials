# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phases 35-37: demo fixtures, demo pack, and pilot package (public-safe)."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.workgraph.common import find_forbidden_keys
from codetrials.workgraph.demo_fixture import DEMO_SCENARIOS, build_demo_fixture
from codetrials.workgraph.demo_pack import generate_demo_pack
from codetrials.workgraph.pilot import PILOT_FILES, build_pilot_package


def test_demo_fixtures_generate() -> None:
    assert len(DEMO_SCENARIOS) == 12
    for scenario in DEMO_SCENARIOS:
        fixture = build_demo_fixture(scenario)
        assert fixture.graph.workgraph_id


def test_demo_pack_public_safe(tmp_path: Path) -> None:
    out = generate_demo_pack("billing-limits-workflow", tmp_path / "pack")
    assert (out / "README.md").is_file()
    assert (out / "15-workgraph-proof.json").is_file()
    for path in out.glob("*.json"):
        assert find_forbidden_keys(json.loads(path.read_text(encoding="utf-8"))) == []
    assert "synthetic" in (out / "README.md").read_text(encoding="utf-8").lower()


def test_pilot_package(tmp_path: Path) -> None:
    out = build_pilot_package(tmp_path / "pilot")
    for name in PILOT_FILES:
        assert (out / name).is_file()
    privacy = (out / "privacy.md").read_text(encoding="utf-8").lower()
    assert "individual" in privacy or "public" in privacy
