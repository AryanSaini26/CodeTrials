"""Runtime staged actions and transactional file changes."""

from __future__ import annotations

import difflib
import uuid
from dataclasses import dataclass
from pathlib import Path

from codetrials.db import RunRepository
from codetrials.db.models import RuntimeStagedActionRecord
from codetrials.runtime.sessions import utc_now

ACTIVE_STAGE_STATUSES = ("proposed", "staged", "approved")


@dataclass(frozen=True, slots=True)
class StageApplyResult:
    committed: int
    rolled_back: int = 0


def stage_file_write(
    history: RunRepository,
    *,
    session_id: str,
    file_path: str,
    content: str,
) -> RuntimeStagedActionRecord:
    _require_session(history, session_id)
    target = _safe_repo_path(history.repo_root, file_path)
    original_existed = target.exists()
    original = target.read_text(encoding="utf-8") if original_existed else None
    record = RuntimeStagedActionRecord(
        id=f"stage-{uuid.uuid4().hex}",
        session_id=session_id,
        action_type="write_file",
        file_path=file_path,
        status="staged",
        proposed_content=content,
        original_content=original,
        original_existed=original_existed,
        diff_text=_diff(
            file_path, original or "", content, from_label="current", to_label="staged"
        ),
        created_at=utc_now(),
        resolved_at=None,
    )
    history.insert_runtime_staged_action(record)
    return record


def stage_file_delete(
    history: RunRepository,
    *,
    session_id: str,
    file_path: str,
) -> RuntimeStagedActionRecord:
    _require_session(history, session_id)
    target = _safe_repo_path(history.repo_root, file_path)
    if not target.exists():
        raise ValueError(f"cannot stage delete for missing file: {file_path}")
    original = target.read_text(encoding="utf-8")
    record = RuntimeStagedActionRecord(
        id=f"stage-{uuid.uuid4().hex}",
        session_id=session_id,
        action_type="delete_file",
        file_path=file_path,
        status="staged",
        proposed_content=None,
        original_content=original,
        original_existed=True,
        diff_text=_diff(file_path, original, "", from_label="current", to_label="deleted"),
        created_at=utc_now(),
        resolved_at=None,
    )
    history.insert_runtime_staged_action(record)
    return record


def approve_staged_action(
    history: RunRepository, staged_action_id: str
) -> RuntimeStagedActionRecord:
    record = _require_staged(history, staged_action_id)
    if record.status not in {"proposed", "staged"}:
        raise ValueError(f"cannot approve staged action in status {record.status}")
    history.update_runtime_staged_action_status(staged_action_id, "approved")
    approved = history.get_runtime_staged_action(staged_action_id)
    if approved is None:
        raise ValueError(f"unknown staged action: {staged_action_id}")
    return approved


def reject_staged_action(
    history: RunRepository, staged_action_id: str
) -> RuntimeStagedActionRecord:
    record = _require_staged(history, staged_action_id)
    if record.status not in {"proposed", "staged", "approved"}:
        raise ValueError(f"cannot reject staged action in status {record.status}")
    history.update_runtime_staged_action_status(staged_action_id, "rejected")
    rejected = history.get_runtime_staged_action(staged_action_id)
    if rejected is None:
        raise ValueError(f"unknown staged action: {staged_action_id}")
    return rejected


def commit_session_staged_actions(history: RunRepository, session_id: str) -> StageApplyResult:
    _require_session(history, session_id)
    committed = 0
    for record in history.list_runtime_staged_actions(session_id, include_resolved=False):
        if record.status != "approved":
            continue
        _apply_record(history.repo_root, record)
        history.update_runtime_staged_action_status(record.id, "committed")
        committed += 1
    return StageApplyResult(committed=committed)


def rollback_session_staged_actions(history: RunRepository, session_id: str) -> StageApplyResult:
    _require_session(history, session_id)
    rolled_back = 0
    for record in history.list_runtime_staged_actions(session_id):
        if record.status != "committed":
            continue
        _restore_record(history.repo_root, record)
        history.update_runtime_staged_action_status(record.id, "rolled_back")
        rolled_back += 1
    return StageApplyResult(committed=0, rolled_back=rolled_back)


def _apply_record(repo_root: Path, record: RuntimeStagedActionRecord) -> None:
    target = _safe_repo_path(repo_root, record.file_path)
    if record.action_type == "write_file":
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(record.proposed_content or "", encoding="utf-8")
        return
    if record.action_type == "delete_file":
        if target.exists():
            target.unlink()
        return
    raise ValueError(f"unsupported staged action: {record.action_type}")


def _restore_record(repo_root: Path, record: RuntimeStagedActionRecord) -> None:
    target = _safe_repo_path(repo_root, record.file_path)
    if record.original_existed:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(record.original_content or "", encoding="utf-8")
    elif target.exists():
        target.unlink()


def _require_session(history: RunRepository, session_id: str) -> None:
    if history.get_runtime_session(session_id) is None:
        raise ValueError(f"unknown runtime session: {session_id}")


def _require_staged(history: RunRepository, staged_action_id: str) -> RuntimeStagedActionRecord:
    record = history.get_runtime_staged_action(staged_action_id)
    if record is None:
        raise ValueError(f"unknown staged action: {staged_action_id}")
    return record


def _safe_repo_path(repo_root: Path, file_path: str) -> Path:
    candidate = (repo_root / file_path).resolve()
    if not candidate.is_relative_to(repo_root.resolve()):
        raise ValueError(f"staged path escapes repository: {file_path}")
    return candidate


def _diff(
    file_path: str,
    original: str,
    proposed: str,
    *,
    from_label: str,
    to_label: str,
) -> str:
    return "".join(
        difflib.unified_diff(
            original.splitlines(keepends=True),
            proposed.splitlines(keepends=True),
            fromfile=f"{from_label}/{file_path}",
            tofile=f"{to_label}/{file_path}",
        )
    )
