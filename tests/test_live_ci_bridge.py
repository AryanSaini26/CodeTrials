# pyright: reportMissingParameterType=false, reportUnknownMemberType=false
"""Batch 8: v3.4 live GitHub Actions CI bridge."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, cast

import pytest
import yaml
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.live.ci import (
    WORKFLOW_MODES,
    explain_github_actions_workflow,
    render_github_actions_workflow,
    strict_gate,
    validate_github_actions_workflow,
)
from codetrials.risk import scan_and_redact
from tests.git_helpers import create_repository

runner = CliRunner()


@pytest.mark.parametrize("mode", WORKFLOW_MODES)
def test_live_ci_workflow_generated_for_all_modes_source_free(mode: str) -> None:
    workflow = render_github_actions_workflow(cast("Any", mode))
    validation = validate_github_actions_workflow(workflow)
    payload = cast("dict[str, object]", yaml.load(workflow, Loader=yaml.BaseLoader))

    assert validation["state"] == "ci_template_ready"
    assert validation["mode"] == mode
    assert "codetrials live assurance run" in workflow
    assert "codetrials live checks preview" in workflow
    assert "codetrials live pr-comment preview" in workflow
    assert "--confirm" not in workflow
    assert "--no-dry-run" not in workflow
    assert not scan_and_redact(workflow, "codetrials-assurance.yml").matches

    permissions = cast("dict[str, object]", payload["permissions"])
    assert permissions["contents"] == "read"
    if mode in {"comment-only", "strict-gate"}:
        assert permissions["pull-requests"] == "write"
    if mode in {"check-required", "strict-gate"}:
        assert permissions["checks"] == "write"
    if mode == "strict-gate":
        assert "Enforce CodeTrials strict gate" in workflow
    else:
        assert "Enforce CodeTrials strict gate" not in workflow


def test_live_ci_workflow_modes_add_expected_dry_run_publish_steps() -> None:
    observe = render_github_actions_workflow("observe-only")
    comment = render_github_actions_workflow("comment-only")
    check = render_github_actions_workflow("check-required")
    strict = render_github_actions_workflow("strict-gate")

    assert "live checks publish" not in observe
    assert "live pr-comment publish" not in observe
    assert "live checks publish" not in comment
    assert "live pr-comment publish" in comment
    assert "live checks publish" in check
    assert "live pr-comment publish" not in check
    assert "live checks publish" in strict
    assert "live pr-comment publish" in strict


def test_live_ci_validation_rejects_unsafe_or_malformed_yaml() -> None:
    workflow = render_github_actions_workflow("observe-only")
    publish_workflow = render_github_actions_workflow("comment-only")

    with pytest.raises(ValueError, match="secret-like"):
        validate_github_actions_workflow(workflow + "\n# TOKEN=super-secret-value\n")
    with pytest.raises(ValueError, match="unsafe"):
        validate_github_actions_workflow(publish_workflow.replace("--dry-run", "--confirm"))
    with pytest.raises(ValueError, match="missing required keys"):
        validate_github_actions_workflow("name: broken\n")
    with pytest.raises(ValueError, match="unknown live CI mode"):
        render_github_actions_workflow(cast("Any", "publish-everything"))


def test_live_ci_explanation_and_strict_gate(tmp_path: Path) -> None:
    workflow = render_github_actions_workflow("strict-gate")
    explanation = explain_github_actions_workflow(workflow)

    assert "Mode: `strict-gate`" in explanation
    assert "Strict gate fails CI" in explanation
    assert "--confirm" not in explanation

    approved = tmp_path / "approved.json"
    blocked = tmp_path / "blocked.json"
    approved.write_text(json.dumps({"recommendation": "approve_with_evidence"}), encoding="utf-8")
    blocked.write_text(json.dumps({"recommendation": "block_until_fixed"}), encoding="utf-8")

    assert strict_gate(approved) == 0
    assert strict_gate(blocked) == 1
    assert strict_gate(tmp_path / "missing.json") == 1


def test_live_ci_cli_generate_validate_explain(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    runner.invoke(app, ["live", "init"])
    workflow_path = root / "codetrials-assurance.yml"
    explain_path = root / "codetrials-assurance.md"

    generate = runner.invoke(
        app,
        [
            "live",
            "ci",
            "github-actions",
            "generate",
            "--mode",
            "comment-only",
            "--out",
            str(workflow_path),
        ],
    )
    validate = runner.invoke(
        app,
        ["live", "ci", "github-actions", "validate", str(workflow_path)],
    )
    explain = runner.invoke(
        app,
        [
            "live",
            "ci",
            "github-actions",
            "explain",
            str(workflow_path),
            "--out",
            str(explain_path),
        ],
    )

    assert generate.exit_code == 0, generate.output
    assert validate.exit_code == 0, validate.output
    assert explain.exit_code == 0, explain.output
    assert "comment-only" in workflow_path.read_text(encoding="utf-8")
    assert "comment-only" in explain_path.read_text(encoding="utf-8")
    assert (root / ".codetrials/live/latest/codetrials-assurance.yml").is_file()
