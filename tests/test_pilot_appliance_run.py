# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false, reportOperatorIssue=false
"""Batch 6: Assessment run orchestration."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.pilot_appliance import run as run_mod
from codetrials.pilot_appliance.common import sign_canonical
from codetrials.pilot_appliance.privacy import assert_pilot_public_artifact, find_raw_pilot_keys


def _seed_module(root: Path, area: str, *, valid: bool = True) -> None:
    latest = root / ".codetrials" / area / "latest"
    latest.mkdir(parents=True, exist_ok=True)
    status = "valid" if valid else "invalid"
    body = {"proof_status": status}
    signed = {**body, "proof_signature": sign_canonical(body)} if valid else body
    (latest / f"{area}-proof.json").write_text(json.dumps(signed), encoding="utf-8")


def test_run_blocked_when_anchor_module_missing(tmp_path: Path) -> None:
    run = run_mod.run_assessment(tmp_path)
    assert run["state"] == "assessment_blocked"
    assert run["blocking_missing_count"] >= 1
    assert_pilot_public_artifact(run, source="assessment-run.json")
    assert find_raw_pilot_keys(run) == []


def test_run_complete_when_anchor_present(tmp_path: Path) -> None:
    _seed_module(tmp_path, "control-tower")
    run = run_mod.run_assessment(tmp_path)
    assert run["state"] == "assessment_complete"
    assert run["modules_ran"] >= 1
    assert run_mod.validate_run(run)["valid"]


def test_full_run_all_modules(tmp_path: Path) -> None:
    for area in ("live", "change", "mcp-trust", "identity", "exposure", "control-tower",
                 "evidence-router"):
        _seed_module(tmp_path, area)
    run = run_mod.run_assessment(tmp_path)
    assert run["state"] == "assessment_complete"
    assert run["modules_ran"] == run["module_count"]
    assert run["optional_missing_count"] == 0


def test_run_blocked_by_connection_plan(tmp_path: Path) -> None:
    _seed_module(tmp_path, "control-tower")
    blocked_plan = {"state": "assessment_blocked"}
    run = run_mod.run_assessment(tmp_path, connection_plan=blocked_plan)
    assert run["state"] == "assessment_blocked"
    assert run["connection_blocked"] is True


def test_run_blocked_by_invalid_scope(tmp_path: Path) -> None:
    _seed_module(tmp_path, "control-tower")
    bad_scope = {"reason_codes": ["ASSESSMENT_SCOPE_INVALID"]}
    run = run_mod.run_assessment(tmp_path, scope=bad_scope)
    assert run["state"] == "assessment_blocked"
    assert run["scope_blocked"] is True


def test_run_is_deterministic(tmp_path: Path) -> None:
    _seed_module(tmp_path, "control-tower")
    a = run_mod.run_assessment(tmp_path)["assessment_run_hash"]
    b = run_mod.run_assessment(tmp_path)["assessment_run_hash"]
    assert a == b


def test_explain_run(tmp_path: Path) -> None:
    _seed_module(tmp_path, "control-tower")
    assert "Assessment run" in run_mod.explain_run(run_mod.run_assessment(tmp_path))
