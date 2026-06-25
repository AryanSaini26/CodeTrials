from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from codetrials.approvals import ApprovalStore


def test_create_pending_approval(tmp_path: Path) -> None:
    store = ApprovalStore(tmp_path)
    approval = store.create(
        agent="codex",
        source="github-pr",
        pr="https://github.com/a/b/pull/1",
        files_changed=3,
        risk_findings="auth_code_change",
        policy_rule="require-review-auth",
        recommended_decision="review",
    )
    assert approval.status == "pending"
    assert approval.agent == "codex"
    assert store.get(approval.id) is not None


def test_runtime_approval_fields_are_persisted(tmp_path: Path) -> None:
    store = ApprovalStore(tmp_path)

    approval = store.create(
        agent="codex",
        source="runtime",
        risk_findings="Review required",
        policy_rule="runtime.policy.review_tests",
        recommended_decision="require_approval",
        runtime_session_id="runtime-session-1",
        runtime_action_id="action-1",
        staged_action_id="stage-1",
        action_summary="modify_test tests/test_auth.py",
        risk_score=0.75,
    )

    loaded = store.get(approval.id)
    assert loaded is not None
    assert loaded.source == "runtime"
    assert loaded.runtime_session_id == "runtime-session-1"
    assert loaded.runtime_action_id == "action-1"
    assert loaded.staged_action_id == "stage-1"
    assert loaded.action_summary == "modify_test tests/test_auth.py"
    assert loaded.risk_score == 0.75


def test_store_migrates_existing_approval_database(tmp_path: Path) -> None:
    db_path = tmp_path / ".codetrials" / "approvals.db"
    db_path.parent.mkdir(parents=True)
    with sqlite3.connect(db_path) as connection:
        connection.execute(
            """
            CREATE TABLE approvals (
                id TEXT PRIMARY KEY,
                agent TEXT,
                source TEXT,
                pr TEXT,
                files_changed INTEGER NOT NULL DEFAULT 0,
                risk_findings TEXT,
                policy_rule TEXT,
                hidden_status TEXT,
                recommended_decision TEXT,
                status TEXT NOT NULL,
                reason TEXT,
                created_at TEXT NOT NULL,
                resolved_at TEXT
            )
            """
        )

    approval = ApprovalStore(tmp_path).create(
        source="runtime",
        runtime_session_id="runtime-session-1",
        action_summary="unknown",
    )

    assert approval.runtime_session_id == "runtime-session-1"
    assert approval.action_summary == "unknown"


def test_list_filters_pending(tmp_path: Path) -> None:
    store = ApprovalStore(tmp_path)
    a = store.create(agent="codex")
    store.create(agent="claude")
    store.resolve(a.id, status="approved", reason="ok")
    pending = store.list_approvals(status="pending")
    assert len(pending) == 1
    assert pending[0].agent == "claude"


def test_approve_and_reject(tmp_path: Path) -> None:
    store = ApprovalStore(tmp_path)
    a = store.create(agent="codex")
    resolved = store.resolve(a.id, status="approved", reason="reviewed auth")
    assert resolved.status == "approved"
    assert resolved.reason == "reviewed auth"
    assert resolved.resolved_at is not None

    b = store.create(agent="claude")
    rejected = store.resolve(b.id, status="rejected", reason="hidden test failed")
    assert rejected.status == "rejected"


def test_cannot_resolve_twice(tmp_path: Path) -> None:
    store = ApprovalStore(tmp_path)
    a = store.create(agent="codex")
    store.resolve(a.id, status="approved", reason="ok")
    with pytest.raises(ValueError):
        store.resolve(a.id, status="rejected", reason="changed my mind")


def test_resolve_unknown_raises(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        ApprovalStore(tmp_path).resolve("nope", status="approved", reason="x")
