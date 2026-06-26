from __future__ import annotations

import sys
from pathlib import Path

import pytest

_SDK_PATH = Path(__file__).resolve().parents[1] / "sdk" / "python"
if str(_SDK_PATH) not in sys.path:
    sys.path.insert(0, str(_SDK_PATH))

from codetrials_runtime import CodeTrialsRuntime, Decision  # noqa: E402

from codetrials.db import RunRepository  # noqa: E402
from codetrials.runtime import create_runtime_session_record  # noqa: E402


def _session(repo_root: Path) -> str:
    history = RunRepository(repo_root)
    record = create_runtime_session_record(
        agent_name="claude-code", raw_intent="Fix auth bug without changing CI",
        repo_id=str(repo_root),
    )
    history.insert_runtime_session(record)
    return record.id


def test_requires_repo_or_base_url() -> None:
    with pytest.raises(ValueError):
        CodeTrialsRuntime(session_id="x")


def test_in_process_preflight_blocks(tmp_path: Path) -> None:
    session_id = _session(tmp_path)
    runtime = CodeTrialsRuntime(repo_root=tmp_path, session_id=session_id, mode="enforce")
    decision = runtime.preflight({"kind": "shell_command", "command": "rm -rf build"})
    assert isinstance(decision, Decision)
    assert decision.allow is False
    assert decision.blocked is True
    assert decision.reason_code


def test_in_process_preflight_allows_safe(tmp_path: Path) -> None:
    session_id = _session(tmp_path)
    runtime = CodeTrialsRuntime(repo_root=tmp_path, session_id=session_id, mode="enforce")
    decision = runtime.preflight({"kind": "shell_command", "command": "ls"})
    assert decision.allow is True


def test_action_alias(tmp_path: Path) -> None:
    session_id = _session(tmp_path)
    runtime = CodeTrialsRuntime(repo_root=tmp_path, session_id=session_id)
    assert runtime.action({"kind": "shell_command", "command": "ls"}).allow is True
