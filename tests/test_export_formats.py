from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from dataclasses import replace
from pathlib import Path

import pytest

from codetrials.db import RunRepository
from codetrials.db.models import SuiteRunRecord
from codetrials.export_formats import EXPORT_FORMATS, render_suite_export
from codetrials.results import Finding, RunStatus
from tests.test_report import sample_result


def _history(tmp_path: Path) -> tuple[RunRepository, str]:
    history = RunRepository(tmp_path)
    history.insert_suite_run(
        SuiteRunRecord(
            id="suite-e", suite_name="Bench", suite_path="s.yaml", repo_root="/repo",
            base_commit="abc", started_at="s", finished_at="f", status="blocked",
            total_runs=0, passed_runs=0, failed_runs=0, blocked_runs=0, error_runs=0,
            average_score=0, artifact_directory="/repo/runs", report_json_path=None,
            report_html_path=None,
        )
    )
    base = sample_result()
    findings = (
        Finding("secret_detected", "critical", "leaked AKIA1234567890ABCDEF", blocking=True),
    )
    status: RunStatus = "blocked"
    history.insert_agent_run(
        "suite-e",
        replace(base, run_id="r1", suite_run_id="suite-e", agent_name="claude",
                task_id="t", status=status, findings=findings),
    )
    return history, "suite-e"


def test_sarif_is_valid_and_redacted(tmp_path: Path) -> None:
    history, sid = _history(tmp_path)
    doc = json.loads(render_suite_export(history, sid, "sarif"))
    assert doc["version"] == "2.1.0"
    results = doc["runs"][0]["results"]
    assert results and results[0]["ruleId"] == "secret_detected"
    assert "AKIA1234567890ABCDEF" not in json.dumps(doc)


def test_junit_is_valid_xml(tmp_path: Path) -> None:
    history, sid = _history(tmp_path)
    root = ET.fromstring(render_suite_export(history, sid, "junit"))
    assert root.tag == "testsuite"
    assert root.get("failures") == "1"


def test_csv_has_header(tmp_path: Path) -> None:
    history, sid = _history(tmp_path)
    csv_text = render_suite_export(history, sid, "csv")
    assert "agent,task_id,status" in csv_text
    assert "claude" in csv_text


def test_splunk_and_datadog_redacted(tmp_path: Path) -> None:
    history, sid = _history(tmp_path)
    splunk = render_suite_export(history, sid, "splunk-hec")
    assert "AKIA1234567890ABCDEF" not in splunk
    datadog = json.loads(render_suite_export(history, sid, "datadog-event"))
    assert datadog[0]["alert_type"] == "warning"


def test_unknown_format_raises(tmp_path: Path) -> None:
    history, sid = _history(tmp_path)
    with pytest.raises(ValueError):
        render_suite_export(history, sid, "nope")


def test_all_formats_render(tmp_path: Path) -> None:
    history, sid = _history(tmp_path)
    for fmt in EXPORT_FORMATS:
        assert render_suite_export(history, sid, fmt)
