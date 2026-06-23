from pathlib import Path
from typing import cast

import pytest
import yaml
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.integrations import render_github_actions, write_github_actions

runner = CliRunner()


def test_canonical_workflow_is_valid_minimal_and_preserves_failed_gate() -> None:
    workflow = render_github_actions()
    payload = cast(
        dict[str, object], yaml.load(workflow, Loader=yaml.BaseLoader)
    )
    assert payload["permissions"] == {"contents": "read"}
    assert "pull_request" in cast(dict[str, object], payload["on"])
    jobs = cast(dict[str, dict[str, object]], payload["jobs"])
    steps = cast(list[dict[str, object]], jobs["codetrials"]["steps"])

    evaluation = next(step for step in steps if step.get("id") == "evaluation")
    assert evaluation["continue-on-error"] == "true"
    assert "--attempts 3 --trace" in str(evaluation["run"])
    markdown = next(step for step in steps if step.get("name") == "Generate PR-ready Markdown")
    assert markdown["if"] == "always()"
    upload = next(step for step in steps if step.get("uses") == "actions/upload-artifact@v4")
    assert upload["if"] == "always()"
    gate = next(step for step in steps if step.get("name") == "Enforce evaluation gate")
    assert "steps.evaluation.outcome == 'failure'" in str(gate["if"])

    example = Path(__file__).parent.parent / "examples/github-actions/codetrials.yml"
    assert example.read_text(encoding="utf-8") == workflow


def test_workflow_generator_and_cli_require_force_for_replacement(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    destination = tmp_path / ".github/workflows/codetrials.yml"
    written = write_github_actions(destination)
    assert written == destination.resolve()
    with pytest.raises(FileExistsError, match="refusing to overwrite"):
        write_github_actions(destination)

    monkeypatch.chdir(tmp_path)
    refused = runner.invoke(app, ["init", "github-actions"])
    replaced = runner.invoke(app, ["init", "github-actions", "--force"])

    assert refused.exit_code == 2
    assert "refusing to overwrite" in refused.stderr
    assert replaced.exit_code == 0
    assert destination.read_text(encoding="utf-8") == render_github_actions()
