# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 2: Gateway storage."""

from __future__ import annotations

from pathlib import Path

from codetrials.gateway.store import (
    RECORD_KINDS,
    clean,
    init_layout,
    is_initialized,
    save_latest,
    status_summary,
)


def test_init_and_status(tmp_path: Path) -> None:
    assert not is_initialized(tmp_path)
    init_layout(tmp_path)
    assert is_initialized(tmp_path)
    for kind in RECORD_KINDS:
        assert (tmp_path / ".codetrials" / "gateway" / kind).is_dir()
    save_latest(tmp_path, "agents.json", {"agent_id": "x"})
    assert status_summary(tmp_path)["agents.json"] is True


def test_clean(tmp_path: Path) -> None:
    init_layout(tmp_path)
    assert clean(tmp_path, confirm=False)
    assert is_initialized(tmp_path)
    assert clean(tmp_path, confirm=True)
    assert not is_initialized(tmp_path)
