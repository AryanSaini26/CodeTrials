# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Tests for the AgentOps CLI group, storage, and reason registry (Phase 2)."""

from __future__ import annotations

from pathlib import Path

from typer.testing import CliRunner

from codetrials.agentops import reasons
from codetrials.agentops.store import (
    LATEST_FILES,
    RECORD_KINDS,
    clean,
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
from codetrials.cli import app

runner = CliRunner()


def test_init_creates_layout(tmp_path: Path) -> None:
    assert is_initialized(tmp_path) is False
    init_layout(tmp_path)
    assert is_initialized(tmp_path) is True
    base = tmp_path / ".codetrials" / "agentops"
    assert (base / "latest").is_dir()
    for kind in RECORD_KINDS:
        assert (base / kind).is_dir()


def test_save_and_load_latest_json_and_yaml(tmp_path: Path) -> None:
    init_layout(tmp_path)
    save_latest(tmp_path, "tasks.json", {"a": 1})
    assert load_latest(tmp_path, "tasks.json") == {"a": 1}
    save_latest(tmp_path, "routing-policy.yaml", "version: '1.0'\n")
    assert load_latest(tmp_path, "routing-policy.yaml") == "version: '1.0'\n"


def test_records_and_latest_pointer(tmp_path: Path) -> None:
    init_layout(tmp_path)
    save_record(tmp_path, "tasks", "cttask_a", {"task_id": "cttask_a"})
    save_record(tmp_path, "tasks", "cttask_b", {"task_id": "cttask_b"})
    assert latest_key(tmp_path, "tasks") == "cttask_b"
    assert load_record(tmp_path, "tasks", "latest") == {"task_id": "cttask_b"}
    assert len(list_records(tmp_path, "tasks")) == 2


def test_status_summary_reports_files_and_counts(tmp_path: Path) -> None:
    init_layout(tmp_path)
    summary = status_summary(tmp_path)
    assert summary["initialized"] is True
    for name in LATEST_FILES:
        assert summary[name] is False
    save_latest(tmp_path, "tasks.json", {"a": 1})
    assert status_summary(tmp_path)["tasks.json"] is True


def test_clean_dry_run_then_confirm(tmp_path: Path) -> None:
    init_layout(tmp_path)
    dry = clean(tmp_path, confirm=False)
    assert dry
    assert (tmp_path / ".codetrials" / "agentops").is_dir()
    clean(tmp_path, confirm=True)
    assert not (tmp_path / ".codetrials" / "agentops").is_dir()


def test_reason_registry_and_worst_decision() -> None:
    assert reasons.is_reason("EARLY_WARNING_SECRET_ACCESS")
    invalid = reasons.reason("AGENTOPS_PROOF_INVALID")
    assert invalid is not None
    assert invalid.default_decision == "route_blocked"
    worst = reasons.worst_decision(("AGENT_HIGH_TRUST_FOR_TASK", "EARLY_WARNING_SECRET_ACCESS"))
    assert worst == "monitor_block"
    assert reasons.worst_decision(()) == "route_to_agent"


def test_cli_init_status_clean(tmp_path: Path) -> None:
    import os
    import subprocess

    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    cwd = os.getcwd()
    os.chdir(tmp_path)
    try:
        assert runner.invoke(app, ["agentops", "init"]).exit_code == 0
        status = runner.invoke(app, ["agentops", "status"])
        assert status.exit_code == 0
        assert "AgentOps status" in status.stdout
        dry = runner.invoke(app, ["agentops", "clean", "--dry-run"])
        assert dry.exit_code == 0
        assert "Dry-run" in dry.stdout
        assert runner.invoke(app, ["agentops", "reasons"]).exit_code == 0
    finally:
        os.chdir(cwd)
