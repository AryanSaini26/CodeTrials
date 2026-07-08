# pyright: reportUnknownMemberType=false

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.pilot.event_store import store_events
from codetrials.pilot.github_artifacts import (
    build_check_payload,
    build_github_summary,
    render_issue_comment,
    render_pr_comment,
    write_check,
    write_issue_comment,
    write_pr_comment,
)
from codetrials.pilot.proof import build_pilot_proof
from codetrials.pilot.refresh import refresh_once
from codetrials.pilot.runtime_report import write_runtime_report
from codetrials.pilot.runtime_store import init_runtime_layout
from codetrials.pilot.security_review import build_security_review_package
from codetrials.pilot.telemetry_normalizer import normalize_event


def _git_init(path: Path) -> None:
    subprocess.run(["git", "init", "-q"], cwd=path, check=True)
    (path / "README.md").write_text("pilot github artifacts\n", encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=path, check=True)
    subprocess.run(
        [
            "git",
            "-c",
            "user.email=t@t",
            "-c",
            "user.name=t",
            "-c",
            "commit.gpgsign=false",
            "commit",
            "-q",
            "-m",
            "init",
        ],
        cwd=path,
        check=True,
    )


def _prepare_complete(repo_root: Path) -> None:
    latest = init_runtime_layout(repo_root)
    event = normalize_event(
        "mcp",
        {
            "tool_category": "repo",
            "permission_category": "file_read",
            "input_label": "repo_internal",
            "decision_category": "allowed",
        },
        0,
    )
    normalized = latest / "normalized-telemetry.json"
    normalized.write_text(
        json.dumps(
            {
                "schema_version": "1.0",
                "event_count": 1,
                "source_counts": {"mcp": 1},
                "events": [event],
                "privacy": "source-free",
            },
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )
    store_events(normalized, latest / "pilot-events.jsonl")
    refresh_once(repo_root, out=latest / "refresh-result.json")
    build_security_review_package(repo_root, repo_root / "pilot-security-review-package")
    write_runtime_report(repo_root, latest / "pilot-report.html", fmt="html")
    build_pilot_proof(repo_root, latest / "pilot-proof.json")


def test_github_summary_represents_fail_warn_pass(tmp_path: Path) -> None:
    assert build_github_summary(tmp_path).state == "fail"

    init_runtime_layout(tmp_path)
    assert build_github_summary(tmp_path).state == "warn"

    ready = tmp_path / "ready"
    ready.mkdir()
    _prepare_complete(ready)
    assert build_github_summary(ready).state == "pass"


def test_github_comments_and_check_payload_are_public_safe(tmp_path: Path) -> None:
    _prepare_complete(tmp_path)
    summary = build_github_summary(tmp_path)
    pr = render_pr_comment(summary)
    issue = render_issue_comment(summary)
    check = build_check_payload(summary)

    assert "Pilot status: PASS" in pr
    assert "State: **pass**" in issue
    assert check["conclusion"] == "success"
    combined = (pr + issue + json.dumps(check, sort_keys=True)).lower()
    for forbidden in ("raw_prompt", "raw_log", "raw_diff", "source_code", "secret_value"):
        assert forbidden not in combined


def test_github_artifact_writers(tmp_path: Path) -> None:
    _prepare_complete(tmp_path)

    pr_summary = write_pr_comment(tmp_path, tmp_path / "pilot-pr-comment.md")
    issue_summary = write_issue_comment(tmp_path, tmp_path / "pilot-issue-comment.md")
    check = write_check(tmp_path, tmp_path / "pilot-check.json")

    assert pr_summary.state == "pass"
    assert issue_summary.state == "pass"
    assert check["state"] == "pass"
    assert (tmp_path / "pilot-pr-comment.md").is_file()
    assert (tmp_path / "pilot-issue-comment.md").is_file()
    assert (tmp_path / "pilot-check.json").is_file()


def test_github_artifact_cli(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _git_init(tmp_path)
    _prepare_complete(tmp_path)
    monkeypatch.chdir(tmp_path)
    runner = CliRunner()

    pr = runner.invoke(app, ["pilot", "pr-comment", "latest", "--out", "pilot-pr-comment.md"])
    assert pr.exit_code == 0, pr.output
    assert "pass" in pr.output

    issue = runner.invoke(
        app,
        ["pilot", "issue-comment", "latest", "--out", "pilot-issue-comment.md"],
    )
    assert issue.exit_code == 0, issue.output

    check = runner.invoke(app, ["pilot", "check", "latest", "--out", "pilot-check.json"])
    assert check.exit_code == 0, check.output
    payload = json.loads((tmp_path / "pilot-check.json").read_text(encoding="utf-8"))
    assert payload["conclusion"] == "success"
