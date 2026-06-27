from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.control_plane import evaluate_firewall_pr, uninstall_firewall_plan
from tests.git_helpers import create_repository

runner = CliRunner()

_BLOCKING_DIFF = """diff --git a/app.py b/app.py
--- a/app.py
+++ b/app.py
@@ -1 +1,2 @@
 print("ok")
+eval(user_input)
"""


def test_firewall_evaluation_writes_audit_artifacts(tmp_path: Path) -> None:
    result = evaluate_firewall_pr(
        repo="AryanSaini26/CodeTrials",
        pr=123,
        diff_text=_BLOCKING_DIFF,
        mode="enforce",
        out_dir=tmp_path / "firewall",
        title="codex updates app",
        branch="codex/fix",
    )

    artifact_dir = Path(result.artifact_directory)
    payload = json.loads((artifact_dir / "firewall-result.json").read_text(encoding="utf-8"))

    assert result.verdict == "block"
    assert result.check_payload.conclusion == "failure"
    assert Path(result.acv_package_path).is_file()
    assert Path(result.policy_proof_path).is_file()
    assert Path(result.comment_path).is_file()
    assert payload["required_check"] == "CodeTrials / agent-pr-gate"


def test_firewall_cli_evaluate_warn_and_enforce(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = create_repository(tmp_path / "repo")
    monkeypatch.chdir(repo)
    diff = repo / "pr.diff"
    diff.write_text(_BLOCKING_DIFF, encoding="utf-8")

    warn = runner.invoke(
        app,
        [
            "firewall",
            "evaluate-pr",
            "--repo",
            "AryanSaini26/CodeTrials",
            "--pr",
            "123",
            "--diff-file",
            str(diff),
            "--out-dir",
            str(repo / ".codetrials" / "firewall"),
        ],
    )
    enforce = runner.invoke(
        app,
        [
            "firewall",
            "evaluate-pr",
            "--repo",
            "AryanSaini26/CodeTrials",
            "--pr",
            "123",
            "--mode",
            "enforce",
            "--diff-file",
            str(diff),
            "--out-dir",
            str(repo / ".codetrials" / "firewall"),
        ],
    )

    assert warn.exit_code == 0
    assert "ACV package:" in warn.stdout
    assert enforce.exit_code == 1


def test_firewall_install_uninstall_and_comment_cli(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = create_repository(tmp_path / "repo")
    monkeypatch.chdir(repo)
    diff = repo / "pr.diff"
    diff.write_text(_BLOCKING_DIFF, encoding="utf-8")
    comment = repo / "comment.md"

    install = runner.invoke(
        app,
        ["firewall", "install", "github", "--repo", "AryanSaini26/CodeTrials"],
    )
    rendered = runner.invoke(
        app,
        [
            "firewall",
            "comment",
            "--repo",
            "AryanSaini26/CodeTrials",
            "--pr",
            "123",
            "--diff-file",
            str(diff),
            "--out",
            str(comment),
        ],
    )
    uninstall = runner.invoke(
        app,
        ["firewall", "uninstall", "github", "--repo", "AryanSaini26/CodeTrials"],
    )

    assert install.exit_code == 0
    assert "DRY RUN" in install.stdout
    assert rendered.exit_code == 0
    assert "PR Firewall" in comment.read_text(encoding="utf-8")
    assert uninstall.exit_code == 0
    assert "DRY RUN" in uninstall.stdout
    assert uninstall_firewall_plan("AryanSaini26/CodeTrials")
