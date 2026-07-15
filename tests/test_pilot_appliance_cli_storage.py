# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false
"""Batch 2: Pilot appliance and assessment CLI and storage."""

from __future__ import annotations

from pathlib import Path

from codetrials.pilot_appliance import store as store_mod
from codetrials.pilot_appliance.privacy import find_raw_pilot_keys
from codetrials.pilot_appliance.reasons import (
    ASSESSMENT_STATES,
    PILOT_REASON_CODES,
    PILOT_STATES,
    REVIEW_STATES,
    SUCCESS_STATES,
)


def test_pilot_store_layout(tmp_path: Path) -> None:
    base = store_mod.PILOT_STORE.init_layout(tmp_path)
    assert base.is_dir()
    assert store_mod.PILOT_STORE.is_initialized(tmp_path)
    for kind in store_mod.PILOT_RECORD_KINDS:
        assert (base / kind).is_dir()


def test_assessment_store_layout(tmp_path: Path) -> None:
    base = store_mod.ASSESSMENT_STORE.init_layout(tmp_path)
    assert base.is_dir()
    for kind in store_mod.ASSESSMENT_RECORD_KINDS:
        assert (base / kind).is_dir()


def test_save_load_and_record(tmp_path: Path) -> None:
    store_mod.PILOT_STORE.init_layout(tmp_path)
    store_mod.PILOT_STORE.save_latest(tmp_path, "pilot-health.json", {"state": "pilot_ready"})
    assert store_mod.PILOT_STORE.load_latest(tmp_path, "pilot-health.json") == {
        "state": "pilot_ready"}
    store_mod.ASSESSMENT_STORE.init_layout(tmp_path)
    store_mod.ASSESSMENT_STORE.save_record(tmp_path, "runs", "r1", {"state": "assessment_complete"})
    assert (store_mod.ASSESSMENT_STORE.base_dir(tmp_path) / "runs" / "r1.json").is_file()


def test_clean_dry_run_then_confirm(tmp_path: Path) -> None:
    store_mod.PILOT_STORE.init_layout(tmp_path)
    assert store_mod.PILOT_STORE.clean(tmp_path, confirm=False)
    assert store_mod.PILOT_STORE.base_dir(tmp_path).is_dir()
    store_mod.PILOT_STORE.clean(tmp_path, confirm=True)
    assert not store_mod.PILOT_STORE.base_dir(tmp_path).is_dir()


def test_pilot_doctor_states(tmp_path: Path) -> None:
    store_mod.PILOT_STORE.init_layout(tmp_path)
    assert store_mod.pilot_doctor(tmp_path)["state"] == "pilot_ready"


def test_assessment_doctor_states(tmp_path: Path) -> None:
    store_mod.ASSESSMENT_STORE.init_layout(tmp_path)
    assert store_mod.assessment_doctor(tmp_path)["state"] == "assessment_blocked"
    store_mod.ASSESSMENT_STORE.save_latest(tmp_path, "assessment-scope.yaml", "scope: x\n")
    assert store_mod.assessment_doctor(tmp_path)["state"] == "assessment_ready"


def test_states_and_reason_codes_defined() -> None:
    assert "pilot_ready" in PILOT_STATES
    assert "assessment_proof_valid" in ASSESSMENT_STATES
    assert "needs_fix" in REVIEW_STATES
    assert "renewal_candidate" in SUCCESS_STATES
    codes = {r.code for r in PILOT_REASON_CODES}
    for expected in ("PILOT_APPLIANCE_INIT_READY", "ASSESSMENT_PROOF_VALID",
                     "PILOT_PRIVACY_VIOLATION", "PILOT_FAKE_CLAIM_REJECTED"):
        assert expected in codes


def test_privacy_keys_recognized() -> None:
    assert find_raw_pilot_keys({"webhook_url": "x"}) == ["webhook_url"]
    assert find_raw_pilot_keys({"review_note": "raw"}) == ["review_note"]
    assert find_raw_pilot_keys({"risk_bucket": "high"}) == []
