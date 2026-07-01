from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import cast

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.incident import (
    COMMENT_MARKER,
    build_incident_issue_draft,
    build_incident_pr_check,
    build_incident_proof,
    render_incident_pr_comment,
    save_incident_proof,
)
from codetrials.incident.store import incident_latest_dir
from tests.git_helpers import create_repository
from tests.test_incident_proof import full_incident_fixture

runner = CliRunner()


def test_incident_pr_comment_snapshot_and_public_safe(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    full_incident_fixture(root)
    save_incident_proof(root, build_incident_proof(root))

    comment = render_incident_pr_comment(root)

    assert comment.startswith(COMMENT_MARKER)
    assert "**Incident decision:** AI CHANGE LIKELY CONTRIBUTED" in comment
    assert "**Failure mode:** payment_regression" in comment
    assert "codetrials incident proof verify" in comment
    for forbidden in ("fixture://", "raw logs", "person@example.com", "sk-live-"):
        assert forbidden not in comment.lower()


def test_incident_pr_check_payload(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    full_incident_fixture(root)
    save_incident_proof(root, build_incident_proof(root))

    payload = build_incident_pr_check(root)

    assert payload["name"] == "CodeTrials Incident Forensics"
    assert payload["status"] == "completed"
    assert payload["conclusion"] == "failure"
    output = payload["output"]
    assert isinstance(output, dict)
    output_payload = cast(Mapping[str, object], output)
    assert "AI CHANGE LIKELY CONTRIBUTED" in str(output_payload["title"])
    assert COMMENT_MARKER in str(output_payload["text"])


def test_incident_issue_draft_dry_run_and_confirm(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    full_incident_fixture(root)
    save_incident_proof(root, build_incident_proof(root))

    dry = build_incident_issue_draft(root, confirm=False)
    confirmed = build_incident_issue_draft(root, confirm=True)

    assert dry.dry_run is True
    assert dry.applied is False
    assert dry.artifact_path is None
    assert confirmed.applied is True
    assert confirmed.artifact_path is not None
    path = Path(confirmed.artifact_path)
    assert path.is_file()
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["labels"]
    assert payload["title"].startswith("[CodeTrials]")


def test_incident_github_artifact_cli(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    full_incident_fixture(root)
    save_incident_proof(root, build_incident_proof(root))
    comment_out = tmp_path / "incident-pr-comment.md"
    check_out = tmp_path / "incident-pr-check.json"

    comment = runner.invoke(app, ["incident", "pr-comment", "latest", "--out", str(comment_out)])
    check = runner.invoke(app, ["incident", "pr-check", "latest", "--out", str(check_out)])
    dry = runner.invoke(app, ["incident", "issue-create", "latest", "--dry-run"])
    rejected = runner.invoke(app, ["incident", "issue-create", "latest"])
    confirmed = runner.invoke(app, ["incident", "issue-create", "latest", "--confirm"])

    assert comment.exit_code == 0
    assert comment_out.read_text(encoding="utf-8").startswith(COMMENT_MARKER)
    assert check.exit_code == 0
    assert json.loads(check_out.read_text(encoding="utf-8"))["status"] == "completed"
    assert dry.exit_code == 0
    assert "Dry run only" in dry.output
    assert rejected.exit_code == 2
    assert confirmed.exit_code == 0
    assert (incident_latest_dir(root) / "github-issue.json").is_file()
