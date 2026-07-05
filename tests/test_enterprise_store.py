# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 2: enterprise storage layout, status, doctor, clean."""

from __future__ import annotations

from pathlib import Path

from codetrials.enterprise.store import (
    LATEST_FILES,
    RECORD_KINDS,
    clean,
    doctor,
    init_layout,
    is_initialized,
    latest_key,
    list_records,
    load_latest,
    load_record,
    save_latest,
    save_record,
    status_summary,
)


def test_init_layout_creates_dirs(tmp_path: Path) -> None:
    assert not is_initialized(tmp_path)
    base = init_layout(tmp_path)
    assert base.is_dir()
    assert is_initialized(tmp_path)
    assert (base / "latest" / "reports").is_dir()
    for kind in RECORD_KINDS:
        assert (base / kind).is_dir()


def test_save_and_load_latest(tmp_path: Path) -> None:
    init_layout(tmp_path)
    save_latest(tmp_path, "integrations.json", {"github_app": "enabled"})
    save_latest(tmp_path, "enterprise-policy.yaml", "profile: github-mcp-ci\n")
    assert load_latest(tmp_path, "integrations.json") == {"github_app": "enabled"}
    assert load_latest(tmp_path, "enterprise-policy.yaml") == "profile: github-mcp-ci\n"
    assert load_latest(tmp_path, "missing.json") is None


def test_records_roundtrip_and_latest_pointer(tmp_path: Path) -> None:
    init_layout(tmp_path)
    save_record(tmp_path, "evaluations", "eval1", {"decision": "gateway_block"})
    save_record(tmp_path, "evaluations", "eval2", {"decision": "gateway_allow"})
    assert latest_key(tmp_path, "evaluations") == "eval2"
    assert load_record(tmp_path, "evaluations", "latest") == {"decision": "gateway_allow"}
    assert len(list_records(tmp_path, "evaluations")) == 2


def test_status_summary_shape(tmp_path: Path) -> None:
    init_layout(tmp_path)
    summary = status_summary(tmp_path)
    assert summary["initialized"] is True
    for name in LATEST_FILES:
        assert name in summary
    for kind in RECORD_KINDS:
        assert summary[kind] == 0


def test_doctor_reports_config_missing_then_ready(tmp_path: Path) -> None:
    init_layout(tmp_path)
    assert doctor(tmp_path)["state"] == "enterprise_config_missing"
    save_latest(tmp_path, "enterprise-config.yaml", "version: '1.0'\n")
    save_latest(tmp_path, "enterprise-policy.yaml", "profile: github-mcp-ci\n")
    result = doctor(tmp_path)
    assert result["state"] == "enterprise_ready"
    assert result["required_missing"] == 0


def test_clean_is_confirm_gated(tmp_path: Path) -> None:
    init_layout(tmp_path)
    targets = clean(tmp_path, confirm=False)
    assert targets  # would remove
    assert is_initialized(tmp_path)  # nothing removed
    clean(tmp_path, confirm=True)
    assert not is_initialized(tmp_path)
