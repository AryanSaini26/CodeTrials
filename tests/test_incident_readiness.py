from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.release.v1_7 import (
    REPORT_STEM,
    v1_7_readiness,
    v1_7_readiness_markdown,
    v1_7_readiness_summary,
    write_readiness_reports,
)

_REPO_ROOT = Path(__file__).resolve().parents[1]


def test_v1_7_readiness_has_no_required_failures() -> None:
    checks = v1_7_readiness(_REPO_ROOT)
    summary = v1_7_readiness_summary(checks)
    by_name = {check.name: check for check in checks}

    assert summary["fail"] == 0
    assert by_name["incident: end-to-end smoke"].status == "ok"
    assert by_name["incident: benchmark smoke"].status == "ok"
    assert by_name["incident: demo pack generation"].status == "ok"
    assert by_name["incident: README"].status == "ok"
    assert by_name["incident: live provider credentials (optional)"].status == "warn"


def test_v1_7_readiness_reports_are_written_and_public_safe(tmp_path: Path) -> None:
    checks = v1_7_readiness(_REPO_ROOT)
    directory = write_readiness_reports(tmp_path, checks)

    json_path = directory / f"{REPORT_STEM}.json"
    md_path = directory / f"{REPORT_STEM}.md"
    html_path = directory / f"{REPORT_STEM}.html"
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    combined = (
        json_path.read_text(encoding="utf-8")
        + md_path.read_text(encoding="utf-8")
        + html_path.read_text(encoding="utf-8")
    )

    assert payload["summary"]["fail"] == 0
    assert any(check["required"] is False for check in payload["checks"])
    assert "Required" in md_path.read_text(encoding="utf-8")
    for forbidden in ("AKIA", "ghp_", "sk-", "fixture://", "raw_private_ref"):
        assert forbidden not in combined


def test_v1_7_readiness_markdown_labels_optional_checks() -> None:
    markdown = v1_7_readiness_markdown(v1_7_readiness(_REPO_ROOT))

    assert "AI Change Incident Forensics and Recovery" in markdown
    assert "incident: live provider credentials (optional) | warn | no" in markdown


def test_v1_7_readiness_cli_writes_reports(tmp_path: Path) -> None:
    out = tmp_path / "readiness.md"
    result = CliRunner().invoke(app, ["v1.7", "readiness", "--out", str(out)])

    assert result.exit_code == 0, result.output
    assert "CodeTrials v1.7 readiness" in result.output
    assert "fail 0" in result.output
    assert out.is_file()
    assert (_REPO_ROOT / ".codetrials" / "readiness" / f"{REPORT_STEM}.json").is_file()
