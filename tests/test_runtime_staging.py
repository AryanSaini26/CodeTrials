from pathlib import Path

import pytest

from codetrials.db import RunRepository
from codetrials.runtime import create_runtime_session_record
from codetrials.runtime.staging import (
    approve_staged_action,
    commit_session_staged_actions,
    reject_staged_action,
    rollback_session_staged_actions,
    stage_file_delete,
    stage_file_write,
)


def _session(root: Path) -> tuple[RunRepository, str]:
    history = RunRepository(root)
    session = create_runtime_session_record(
        agent_name="codex",
        raw_intent="Fix docs",
        repo_id=str(root),
    )
    history.insert_runtime_session(session)
    return history, session.id


def test_file_write_can_be_staged_approved_committed_and_rolled_back(tmp_path: Path) -> None:
    history, session_id = _session(tmp_path)
    target = tmp_path / "README.md"
    target.write_text("before\n", encoding="utf-8")

    staged = stage_file_write(
        history,
        session_id=session_id,
        file_path="README.md",
        content="after\n",
    )
    approved = approve_staged_action(history, staged.id)
    committed = commit_session_staged_actions(history, session_id)
    assert target.read_text(encoding="utf-8") == "after\n"
    rolled_back = rollback_session_staged_actions(history, session_id)

    assert staged.status == "staged"
    assert "-before" in staged.diff_text
    assert "+after" in staged.diff_text
    assert approved.status == "approved"
    assert committed.committed == 1
    assert rolled_back.rolled_back == 1
    assert target.read_text(encoding="utf-8") == "before\n"


def test_file_delete_can_be_staged_rejected_and_path_escape_is_blocked(tmp_path: Path) -> None:
    history, session_id = _session(tmp_path)
    target = tmp_path / "obsolete.txt"
    target.write_text("old\n", encoding="utf-8")

    staged = stage_file_delete(history, session_id=session_id, file_path="obsolete.txt")
    rejected = reject_staged_action(history, staged.id)

    assert staged.action_type == "delete_file"
    assert rejected.status == "rejected"
    assert target.read_text(encoding="utf-8") == "old\n"
    with pytest.raises(ValueError, match="escapes repository"):
        stage_file_write(
            history,
            session_id=session_id,
            file_path="../outside.txt",
            content="nope\n",
        )
