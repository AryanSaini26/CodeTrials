# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phases 28-30: demo fixtures, demo pack, and pilot package (public-safe)."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.rollout.demo_fixture import DEMO_SCENARIOS, build_demo_fixture
from codetrials.rollout.demo_pack import generate_demo_pack
from codetrials.rollout.evidence import find_forbidden_keys
from codetrials.rollout.pilot import PILOT_FILES, build_pilot_package

_REPO_ROOT = Path(__file__).resolve().parents[1]


def test_demo_fixtures_generate() -> None:
    assert len(DEMO_SCENARIOS) == 9
    for scenario in DEMO_SCENARIOS:
        fixture = build_demo_fixture(scenario)
        assert fixture.evidence.evidence_id


def test_demo_pack_public_safe(tmp_path: Path) -> None:
    out = generate_demo_pack("org-agent-rollout", tmp_path / "pack", repo_root=_REPO_ROOT)
    assert (out / "README.md").is_file()
    assert (out / "16-rollout-proof.json").is_file()
    for path in out.glob("*.json"):
        assert find_forbidden_keys(json.loads(path.read_text(encoding="utf-8"))) == []
    readme = (out / "README.md").read_text(encoding="utf-8")
    assert "synthetic" in readme.lower()


def test_pilot_package(tmp_path: Path) -> None:
    out = build_pilot_package(tmp_path / "pilot")
    for name in PILOT_FILES:
        assert (out / name).is_file()
    privacy = (out / "privacy.md").read_text(encoding="utf-8").lower()
    assert "no individual" in privacy or "aggregate" in privacy
