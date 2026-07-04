# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 2: WorkGraph storage layout, latest pointers, records, status, and clean."""

from __future__ import annotations

from pathlib import Path

from codetrials.workgraph.store import (
    RECORD_KINDS,
    clean,
    init_layout,
    is_initialized,
    latest_key,
    list_records,
    load_latest,
    load_record,
    save_latest,
    save_record,
    status_summary,
)


def test_init_and_status(tmp_path: Path) -> None:
    assert not is_initialized(tmp_path)
    init_layout(tmp_path)
    assert is_initialized(tmp_path)
    for kind in RECORD_KINDS:
        assert (tmp_path / ".codetrials" / "workgraph" / kind).is_dir()
    assert status_summary(tmp_path)["initialized"] is True


def test_latest_and_records(tmp_path: Path) -> None:
    init_layout(tmp_path)
    save_latest(tmp_path, "workgraph.json", {"workgraph_id": "ctwg_x"})
    assert load_latest(tmp_path, "workgraph.json") == {"workgraph_id": "ctwg_x"}
    save_record(tmp_path, "graphs", "g1", {"a": 1})
    assert latest_key(tmp_path, "graphs") == "g1"
    assert load_record(tmp_path, "graphs", "latest") == {"a": 1}
    assert len(list_records(tmp_path, "graphs")) == 1


def test_yaml_latest(tmp_path: Path) -> None:
    init_layout(tmp_path)
    save_latest(tmp_path, "playbook.yaml", "version: '1.0'\n")
    assert "version" in str(load_latest(tmp_path, "playbook.yaml"))


def test_clean(tmp_path: Path) -> None:
    init_layout(tmp_path)
    assert clean(tmp_path, confirm=False)
    assert is_initialized(tmp_path)
    clean(tmp_path, confirm=True)
    assert not is_initialized(tmp_path)
