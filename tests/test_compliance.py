from __future__ import annotations

import json
import zipfile
from dataclasses import replace
from pathlib import Path
from typing import cast

from codetrials.compliance import (
    AUDIT_SCHEMA_VERSION,
    build_audit_record,
    render_markdown,
    write_zip,
)
from codetrials.db import RunRepository
from codetrials.db.models import SuiteRunRecord
from codetrials.results import Finding, RunStatus
from tests.test_report import sample_result


def _history(tmp_path: Path) -> RunRepository:
    history = RunRepository(tmp_path)
    history.insert_suite_run(
        SuiteRunRecord(
            id="suite-a", suite_name="Audit", suite_path="suite.yaml", repo_root=str(tmp_path),
            base_commit="abc123", started_at="2026-01-01T00:00:00", finished_at="x",
            status="blocked", total_runs=1, passed_runs=0, failed_runs=0, blocked_runs=1,
            error_runs=0, average_score=40, artifact_directory=str(tmp_path / "runs"),
            report_json_path=None, report_html_path=None,
        )
    )
    base = sample_result()
    status: RunStatus = "blocked"
    history.insert_agent_run(
        "suite-a",
        replace(
            base, run_id="r1", suite_run_id="suite-a", agent_name="codex", task_id="fix",
            status=status,
            findings=(Finding("secret_detected", "critical", "redacted", blocking=True),),
        ),
    )
    return history


def test_audit_record_structure(tmp_path: Path) -> None:
    export = build_audit_record(_history(tmp_path), "suite-a")
    record = export.record
    assert record["schema_version"] == AUDIT_SCHEMA_VERSION
    assert "codetrials_version" in record
    suite = cast("dict[str, object]", record["suite"])
    assert suite["base_commit"] == "abc123"
    runs = cast("list[dict[str, object]]", record["runs"])
    assert runs[0]["agent"] == "codex"
    findings = cast("list[dict[str, object]]", runs[0]["findings"])
    assert findings[0]["category"] == "secret_detected"


def test_render_markdown(tmp_path: Path) -> None:
    markdown = render_markdown(build_audit_record(_history(tmp_path), "suite-a"))
    assert "# Audit record — Audit" in markdown
    assert "codex" in markdown
    assert "evidence verify" in markdown


def test_record_is_json_serializable(tmp_path: Path) -> None:
    export = build_audit_record(_history(tmp_path), "suite-a")
    assert json.dumps(export.record)  # does not raise


def test_write_zip_contains_both_formats(tmp_path: Path) -> None:
    export = build_audit_record(_history(tmp_path), "suite-a")
    out = tmp_path / "audit.zip"
    write_zip(export, out)
    with zipfile.ZipFile(out) as archive:
        names = set(archive.namelist())
    assert names == {"audit.json", "audit.md"}
