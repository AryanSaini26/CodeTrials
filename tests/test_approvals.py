from __future__ import annotations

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
