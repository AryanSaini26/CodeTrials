from __future__ import annotations

import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import MagicMock, call, patch
from urllib.error import HTTPError, URLError

import pytest

from codetrials.db import RunRepository
from codetrials.git.diff import capture_diff
from codetrials.git.repo import GitError
from codetrials.oracle import evaluate_differential
from codetrials.risk.secrets import scan_and_redact
from codetrials.runtime import CommandResult, CommandRunner, create_runtime_session_record
from codetrials.runtime.normalizer import normalize_runtime_source
from codetrials.runtime.proxy import RuntimeProxy
from codetrials.runtime.tool_gateway import (
    ToolDefinition,
    _public_address,  # pyright: ignore[reportPrivateUsage]
    _send,  # pyright: ignore[reportPrivateUsage]
)
from codetrials.sandbox.docker import DockerCommandRunner
from codetrials.schemas import SandboxConfig, VerificationConfig
from codetrials.schemas.suite import ProbeConfig
from codetrials.storage.artifacts import ArtifactStore
from codetrials.verify import evaluate_baseline, evaluate_reference


def test_worktree_metadata_and_cleanup(tmp_path: Path) -> None:
    (tmp_path / ".git").write_text("tracked")
    runner = DockerCommandRunner(tmp_path, SandboxConfig(type="docker", memory="128m"))
    args = runner.docker_argv("sample", (), ("true",))
    assert "--memory-swap" in args
    assert any(a.endswith(":/work/.git:ro") for a in args)
    with (
        patch("codetrials.runtime.CommandRunner.run", side_effect=KeyboardInterrupt),
        patch.object(runner, "_force_remove") as cleanup,
        pytest.raises(KeyboardInterrupt),
    ):
        runner.run(["true"], cwd=tmp_path, timeout_seconds=1)
    cleanup.assert_called_once()
    with pytest.raises(GitError, match="metadata"):
        capture_diff(tmp_path, expected_pointer=b"original")
    with pytest.raises(ValueError):
        SandboxConfig(image="-invalid")


def test_tool_destinations() -> None:
    with pytest.raises(ValueError):
        ToolDefinition(name="example", url="ftp://example.org")
    with pytest.raises(URLError):
        _public_address("127.0.0.1", 8080)


def test_normalization_and_log_filtering() -> None:
    for label in ["SAMPLE_API_KEY", "DB_PASSWORD", "APP_TOKEN", "ADMIN_PRIVATE_KEY"]:
        assert "samplevalue" not in scan_and_redact(label + "=samplevalue", "test").text
    event = normalize_runtime_source(
        {"kind": "argv", "argv": ["git", "-C", ".", "status"]}, session_id="s"
    )
    assert event.action_type == "git_status"


def test_decision_sequences_are_serialized(tmp_path: Path) -> None:
    repo = RunRepository(tmp_path)
    session = create_runtime_session_record(
        agent_name="test", raw_intent="ordinary work", repo_id="test"
    )
    repo.insert_runtime_session(session)
    proxy = RuntimeProxy(tmp_path, mode="enforce")

    def submit(i: int) -> None:
        proxy.preflight(session.id, {"kind": "file_write", "path": f"unit{i}.py"})

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(submit, range(12)))
    rows = repo.list_runtime_actions(session.id)
    assert sorted(entry.action.sequence_number for entry in rows) == list(range(1, 13))


def test_all_verification_phases_use_their_own_worktree_runner(tmp_path: Path) -> None:
    manager, sandbox, host = MagicMock(), MagicMock(), MagicMock()
    paths = [tmp_path / name for name in ("baseline", "ref", "probe", "agent")]
    manager.create.side_effect = paths[:3]
    runners = [MagicMock() for _ in paths]
    for runner in runners:
        runner.run.return_value = CommandResult(
            argv=("check",), exit_code=0, duration_ms=1, stdout="ok", stderr=""
        )
    sandbox.command_runner.side_effect = runners
    steps = (VerificationConfig(name="check", command=["check"]),)
    assert evaluate_baseline(
        manager=manager,
        verifier=host,
        sandbox=sandbox,
        run_id="r",
        base_commit="base",
        steps=steps,
        default_timeout_seconds=1,
    ).valid
    assert evaluate_reference(
        manager=manager,
        verifier=host,
        sandbox=sandbox,
        run_id="r",
        reference_ref="ref",
        steps=steps,
        default_timeout_seconds=1,
    ).all_passed
    result = evaluate_differential(
        manager=manager,
        runner=host,
        sandbox=sandbox,
        run_id="r",
        reference_ref="ref",
        agent_worktree=paths[3],
        probes=(ProbeConfig(name="probe", command=["check"]),),
        default_timeout_seconds=1,
    )
    assert result.evaluated and not result.divergence_count
    assert sandbox.command_runner.call_args_list == [call(path) for path in paths]
    for runner, path in zip(runners, paths, strict=True):
        runner.run.assert_called_once()
        assert runner.run.call_args.kwargs["cwd"] == path
    assert manager.cleanup.call_count == 3
    host.run.assert_not_called()


def test_gateway_bounds_reads_and_never_follows_redirects() -> None:
    tool = ToolDefinition(name="example", url="http://example.org/tool")
    with (
        patch("codetrials.runtime.tool_gateway._public_address", return_value="192.0.2.1"),
        patch("socket.create_connection") as connect,
        patch("http.client.HTTPConnection") as client,
    ):
        response = client.return_value.getresponse.return_value.__enter__.return_value
        response.status = 302
        with pytest.raises(HTTPError):
            _send(tool, b"{}", 1)
        connect.assert_called_once()
        response.read.assert_not_called()
        response.status = 200
        response.read.return_value = b"0" * ((1 << 20) + 1)
        with pytest.raises(URLError, match="too large"):
            _send(tool, b"{}", 1)
        response.read.assert_called_once_with((1 << 20) + 1)


def test_command_and_flight_artifacts_preserve_structure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    value = "example\r\nlocal-value"
    monkeypatch.setenv("TEST_INPUT", value)
    monkeypatch.setenv("SHORT_SETTING", "on")
    monkeypatch.setenv("EMPTY_SECRET", "")
    result = CommandRunner().run(
        [sys.executable, "-c", "import sys; print(sys.argv[1]); print('on')", value],
        cwd=tmp_path,
        pass_env=["TEST_INPUT", "SHORT_SETTING", "EMPTY_SECRET"],
        timeout_seconds=5,
    )
    assert result.argv[-1] == "[REDACTED]"
    assert result.stdout == "[REDACTED]\non\n"
    store = ArtifactStore(tmp_path, "redaction")
    store.write_json(
        "flight/commands.json",
        {"commands": ['APP_TOKEN="unit test value"', "plain\ntext"]},
        kind="commands",
    )
    data = json.loads((store.run_root / "flight/commands.json").read_text())
    assert data == {"commands": ["[REDACTED:secret_assignment]", "plain\ntext"]}
