# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 2: Trust CLI storage — init/status/doctor/clean and record round-trips."""

from __future__ import annotations

from pathlib import Path

from codetrials.trust import reasons
from codetrials.trust.store import (
    RECORD_KINDS,
    clean,
    doctor,
    init_layout,
    is_initialized,
    latest_key,
    list_records,
    load_record,
    save_latest,
    save_record,
    status_summary,
)


def test_init_creates_layout(tmp_path: Path) -> None:
    assert not is_initialized(tmp_path)
    base = init_layout(tmp_path)
    assert is_initialized(tmp_path)
    for kind in RECORD_KINDS:
        assert (base / kind).is_dir()


def test_record_round_trip(tmp_path: Path) -> None:
    init_layout(tmp_path)
    save_record(tmp_path, "evidence", "e1", {"evidence_id": "e1"})
    save_record(tmp_path, "evidence", "e2", {"evidence_id": "e2"})
    assert latest_key(tmp_path, "evidence") == "e2"
    assert load_record(tmp_path, "evidence", "latest") == {"evidence_id": "e2"}
    assert len(list_records(tmp_path, "evidence")) == 2


def test_status_summary(tmp_path: Path) -> None:
    init_layout(tmp_path)
    summary = status_summary(tmp_path)
    assert summary["initialized"] is True
    assert summary["evidence-index.json"] is False


def test_doctor_states(tmp_path: Path) -> None:
    assert doctor(tmp_path)["state"] == "trust_evidence_missing"
    init_layout(tmp_path)
    result = doctor(tmp_path)
    assert result["state"] == "trust_evidence_indexed"
    assert result["required_missing"] == 2


def test_clean_dry_run_and_confirm(tmp_path: Path) -> None:
    init_layout(tmp_path)
    save_latest(tmp_path, "trust-score.json", {"x": 1})
    assert clean(tmp_path, confirm=False)
    assert is_initialized(tmp_path)
    clean(tmp_path, confirm=True)
    assert not is_initialized(tmp_path)


def test_reason_codes_and_vocab() -> None:
    assert reasons.is_reason("TRUST_PROOF_INVALID")
    code = reasons.reason("TRUST_EVIDENCE_MISSING")
    assert code is not None and code.severity == "high"
    assert len(reasons.TRUST_REASON_CODES) == 10
    assert reasons.worst_score_bucket(("high", "low", "medium")) == "low"
    assert "iso_42001" in reasons.FRAMEWORK_CATEGORIES
    assert len(reasons.CONTROL_CATEGORIES) == 21
