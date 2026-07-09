# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 16: console demo export."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.console.common import find_forbidden_keys
from codetrials.console.demo_export import DEMO_FILES, generate_demo_export


def test_demo_export_generates_all_files(tmp_path: Path) -> None:
    out = generate_demo_export(tmp_path / "demo")
    for name in DEMO_FILES:
        assert (out / name).is_file(), name


def test_demo_export_is_source_free_and_honest(tmp_path: Path) -> None:
    out = generate_demo_export(tmp_path / "demo")
    readme = (out / "README.md").read_text(encoding="utf-8").lower()
    assert "local demo" in readme
    for banned in ("revenue", "customers trust", "production telemetry", "fortune 500"):
        assert banned not in readme
    state = json.loads((out / "console-state.json").read_text(encoding="utf-8"))
    assert find_forbidden_keys(state) == []
    verification = json.loads((out / "proof-verification.json").read_text(encoding="utf-8"))
    assert "state" in verification


def test_demo_export_walkthrough_and_scripts(tmp_path: Path) -> None:
    out = generate_demo_export(tmp_path / "demo")
    assert "connect" in (out / "demo-script-3min.md").read_text(encoding="utf-8").lower()
    assert "walkthrough" in (out / "walkthrough.md").read_text(encoding="utf-8").lower()
    assert "screenshot" in (out / "screenshot-checklist.md").read_text(encoding="utf-8").lower()


def test_demo_export_scenario(tmp_path: Path) -> None:
    out = generate_demo_export(tmp_path / "demo", scenario="proof-tamper")
    state = json.loads((out / "console-state.json").read_text(encoding="utf-8"))
    assert state["proofs"]["state"] == "console_proofs_invalid"
