from __future__ import annotations

import json
from pathlib import Path

import pytest

from codetrials.auditlog import (
    AuditLogError,
    AuditLogStore,
    entries_to_csv,
    entries_to_json,
)


def test_record_and_list(tmp_path: Path) -> None:
    store = AuditLogStore(tmp_path)
    store.record("report_uploaded", actor="alice", org="acme", metadata={"visibility": "private"})
    store.record("policy_changed", actor="bob")
    entries = store.list()
    assert len(entries) == 2
    assert entries[0].action in ("report_uploaded", "policy_changed")


def test_unknown_action_rejected(tmp_path: Path) -> None:
    with pytest.raises(AuditLogError):
        AuditLogStore(tmp_path).record("nope", actor="alice")


def test_forbidden_metadata_rejected(tmp_path: Path) -> None:
    store = AuditLogStore(tmp_path)
    for key in ("diff", "source", "prompt", "secret", "file_path"):
        with pytest.raises(AuditLogError):
            store.record("report_uploaded", actor="a", metadata={key: "x"})


def test_export_json_and_csv(tmp_path: Path) -> None:
    store = AuditLogStore(tmp_path)
    store.record("user_login", actor="alice", org="acme")
    entries = store.list()
    data = json.loads(entries_to_json(entries))
    assert data[0]["action"] == "user_login"
    csv_text = entries_to_csv(entries)
    assert "user_login" in csv_text
    assert "id,ts,actor" in csv_text


def test_no_secret_leaks_in_export(tmp_path: Path) -> None:
    store = AuditLogStore(tmp_path)
    store.record("report_uploaded", actor="alice", metadata={"visibility": "private"})
    text = entries_to_json(store.list())
    assert "AKIA" not in text  # nothing sensitive ever stored
