from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.control_plane import adapter_diff_or_error, adapter_install_plan

runner = CliRunner()


def test_adapter_install_plans_are_dry_run() -> None:
    gitlab = adapter_install_plan("gitlab", "group/project", "codetrials.policy.yaml")
    bitbucket = adapter_install_plan("bitbucket", "workspace/repo", "codetrials.policy.yaml")

    assert gitlab.dry_run
    assert gitlab.platform == "gitlab"
    assert any("required check" in step for step in bitbucket.steps)


def test_adapter_diff_requires_token_or_fixture(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GITLAB_TOKEN", raising=False)

    assert "eval(user_input)" in adapter_diff_or_error("gitlab", "fixture/gitlab")
    try:
        adapter_diff_or_error("gitlab", "real/group")
    except ValueError as error:
        assert "GITLAB_TOKEN" in str(error)
    else:  # pragma: no cover - defensive
        raise AssertionError("expected missing-token error")


def test_gitlab_and_bitbucket_fixture_cli(tmp_path: Path) -> None:
    gitlab = runner.invoke(
        app,
        [
            "firewall",
            "evaluate-merge-request",
            "--project",
            "fixture/gitlab",
            "--mr",
            "1",
            "--out-dir",
            str(tmp_path / "firewall"),
        ],
    )
    bitbucket = runner.invoke(
        app,
        [
            "firewall",
            "evaluate-pull-request",
            "--repo",
            "fixture/bitbucket",
            "--pr",
            "1",
            "--out-dir",
            str(tmp_path / "firewall"),
        ],
    )
    install = runner.invoke(
        app,
        ["firewall", "install", "gitlab", "--project", "fixture/gitlab"],
    )

    assert gitlab.exit_code == 1
    assert "GitLab MR firewall verdict: block" in gitlab.stdout
    assert bitbucket.exit_code == 1
    assert "Bitbucket PR firewall verdict: block" in bitbucket.stdout
    assert install.exit_code == 0
    assert "DRY RUN" in install.stdout
