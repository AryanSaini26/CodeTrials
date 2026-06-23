from __future__ import annotations

from pathlib import Path

import pytest

from codetrials.config import ConfigError, load_suite
from codetrials.git.worktree import WorktreeManager
from codetrials.oracle import evaluate_differential
from codetrials.runtime import CommandResult, CommandRunner
from codetrials.schemas.suite import ProbeConfig
from codetrials.verify.differential import compare_probe
from tests.git_helpers import git


def _result(stdout: str, exit_code: int = 0, stderr: str = "") -> CommandResult:
    return CommandResult(
        argv=("probe",), exit_code=exit_code, duration_ms=1, stdout=stdout, stderr=stderr
    )


def test_matching_output_does_not_diverge() -> None:
    probe = ProbeConfig(name="p", command=["echo", "x"])
    outcome = compare_probe(probe, _result("ok\n"), _result("ok\n"))
    assert not outcome.diverged
    assert outcome.divergence_fields == ()
    assert outcome.public_preview is None


def test_divergent_stdout_is_detected() -> None:
    probe = ProbeConfig(name="p", command=["echo", "x"])
    outcome = compare_probe(probe, _result("expected\n"), _result("wrong\n"))
    assert outcome.diverged
    assert "stdout" in outcome.divergence_fields
    assert outcome.public_preview is not None


def test_exit_code_divergence() -> None:
    probe = ProbeConfig(name="p", command=["x"], compare_stdout=False, compare_exit_code=True)
    outcome = compare_probe(probe, _result("", exit_code=0), _result("", exit_code=1))
    assert outcome.diverged
    assert "exit_code" in outcome.divergence_fields


def test_normalization_ignores_trailing_whitespace() -> None:
    probe = ProbeConfig(name="p", command=["x"], normalize_stdout=True)
    outcome = compare_probe(probe, _result("a  \nb\n"), _result("a\nb"))
    assert not outcome.diverged


def test_hidden_probe_preview_suppressed() -> None:
    probe = ProbeConfig(name="secret", command=["x"], visibility="hidden")
    outcome = compare_probe(probe, _result("expected"), _result("leaked-detail"))
    assert outcome.diverged
    assert outcome.public_preview is None  # hidden output not revealed
    revealed = compare_probe(
        probe, _result("expected"), _result("leaked"), reveal_hidden_output=True
    )
    assert revealed.public_preview is not None


def test_schema_requires_reference_ref(tmp_path: Path) -> None:
    suite = """version: "0.1"
name: diff
repo: {path: .}
agents:
  - name: a
    command_template: [echo, "{task_file}"]
tasks:
  - id: t
    title: T
    prompt: p
    differential:
      probes:
        - name: probe
          command: [echo, x]
"""
    path = tmp_path / "suite.yaml"
    path.write_text(suite, encoding="utf-8")
    with pytest.raises(ConfigError, match="reference_ref"):
        load_suite(path)


def _build_repo(path: Path) -> tuple[str, str]:
    path.mkdir()
    git(path, "init", "-b", "main")
    git(path, "config", "user.name", "T")
    git(path, "config", "user.email", "t@t.local")
    (path / ".gitignore").write_text(".codetrials/\n", encoding="utf-8")
    (path / "value.txt").write_text("reference\n", encoding="utf-8")
    git(path, "add", "-A")
    git(path, "commit", "-m", "reference")
    reference = git(path, "rev-parse", "HEAD").stdout.strip()
    return reference, str(path)


def test_evaluate_differential_against_worktrees(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    reference, _ = _build_repo(repo)
    manager = WorktreeManager(repo)
    # Agent worktree where value.txt diverges from the reference.
    agent_worktree = manager.create("agent-run-1", reference)
    (agent_worktree / "value.txt").write_text("agent-different\n", encoding="utf-8")
    probe = ProbeConfig(
        name="read-value",
        command=["cat", "value.txt"],
        compare_stdout=True,
        compare_exit_code=True,
    )
    try:
        result = evaluate_differential(
            manager=manager,
            runner=CommandRunner(),
            run_id="agent-run-1",
            reference_ref=reference,
            agent_worktree=agent_worktree,
            probes=(probe,),
            default_timeout_seconds=30,
        )
    finally:
        manager.cleanup("agent-run-1")

    assert result.evaluated
    assert result.divergence_count == 1


def test_no_reference_means_not_evaluated(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    _build_repo(repo)
    result = evaluate_differential(
        manager=WorktreeManager(repo),
        runner=CommandRunner(),
        run_id="x",
        reference_ref=None,
        agent_worktree=repo,
        probes=(),
        default_timeout_seconds=30,
    )
    assert not result.evaluated
