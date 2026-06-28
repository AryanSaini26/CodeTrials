"""Tests for the Agent Execution Kernel object model and store (Phase 2)."""

from __future__ import annotations

from pathlib import Path

import pytest

from codetrials.kernel import (
    EXECUTION_BACKENDS,
    ExecutionCell,
    KernelModelError,
    bytes_bucket,
    can_transition,
    is_backend,
    list_cells,
    load_cell,
    new_cell_id,
    resolve_cell,
    save_cell,
)
from codetrials.kernel.model import (
    ExecutionFileEvent,
    ExecutionManifest,
    ExecutionNetworkEvent,
    ExecutionSecretEvent,
)


def _cell(backend: str = "local-sim", status: str = "created") -> ExecutionCell:
    return ExecutionCell(
        cell_id="cell_test",
        repo_ref_hash="abc",
        runtime_session_id="sess_1",
        intent_hash="intent",
        policy_hash="policy",
        backend=backend,
        workspace_root="/home/user/secret-project/work",
        created_at="2026-06-28T00:00:00Z",
        status=status,
    )


def test_backend_enum_validates() -> None:
    for backend in EXECUTION_BACKENDS:
        assert is_backend(backend)
        _cell(backend=backend).validate()
    assert not is_backend("vmware")
    with pytest.raises(KernelModelError):
        _cell(backend="vmware").validate()


def test_cell_records_hashes_and_modes() -> None:
    cell = _cell()
    cell.validate()
    assert cell.policy_hash == "policy"
    assert cell.intent_hash == "intent"
    assert cell.network_mode == "deny"
    assert cell.secret_mode == "deny"
    assert cell.filesystem_mode == "workspace_scoped"


def test_status_transitions_validate() -> None:
    assert can_transition("created", "running")
    assert can_transition("running", "stopped")
    assert can_transition("stopped", "running")
    assert not can_transition("destroyed", "running")
    assert not can_transition("created", "stopped")
    cell = _cell()
    running = cell.with_status("running")
    assert running.status == "running"
    with pytest.raises(KernelModelError):
        cell.with_status("stopped")


def test_public_dict_excludes_raw_workspace_path() -> None:
    cell = _cell()
    public = cell.to_public_dict()
    serialized = str(public)
    assert "/home/user/secret-project" not in serialized
    assert "workspace_root" not in public
    assert public["workspace_root_hash"]
    assert public["hard_isolation"] is False


def test_hardened_backend_is_hard_isolation() -> None:
    assert _cell(backend="hardened-container").hard_isolation is True
    assert _cell(backend="local-sim").hard_isolation is False


def test_bytes_bucket() -> None:
    assert bytes_bucket(0) == "0"
    assert bytes_bucket(500) == "1-1k"
    assert bytes_bucket(50_000) == "1k-100k"
    assert bytes_bucket(5_000_000) == "100k-10m"
    assert bytes_bucket(50_000_000) == ">10m"


def test_event_validation() -> None:
    fs = ExecutionFileEvent(
        "fs_1", "cell_test", "read", "secret", "h", "block", ("SECRET_READ_DENIED",), "t"
    )
    fs.validate()
    assert fs.to_dict()["reason_codes"] == ["SECRET_READ_DENIED"]
    with pytest.raises(KernelModelError):
        ExecutionFileEvent(
            "fs_2", "cell_test", "teleport", "secret", "h", "block", (), "t"
        ).validate()

    net = ExecutionNetworkEvent(
        "net_1", "cell_test", "blocked", "h", "https", "block", (), "0", "t"
    )
    net.validate()
    with pytest.raises(KernelModelError):
        ExecutionNetworkEvent(
            "net_2", "cell_test", "blocked", "h", "https", "block", (), "huge", "t"
        ).validate()

    secret = ExecutionSecretEvent("sec_1", "cell_test", "cloud_key", "h", "block", (), "t")
    secret.validate()
    with pytest.raises(KernelModelError):
        ExecutionSecretEvent("sec_2", "cell_test", "nope", "h", "block", (), "t").validate()


def test_manifest_serializes() -> None:
    manifest = ExecutionManifest(
        manifest_version="1.0", cell_id="cell_test", backend="local-sim",
        intent_hash="i", policy_hash="p", repo_ref_hash="r", created_at="t",
        command_count=1, file_event_count=2, network_event_count=0, secret_event_count=1,
        decision="block", reason_codes=("SECRET_READ_DENIED",),
        artifact_hashes={"fs": "x"},
    )
    data = manifest.to_dict()
    assert data["reason_codes"] == ["SECRET_READ_DENIED"]
    assert data["decision"] == "block"


def test_store_roundtrip(tmp_path: Path) -> None:
    cell = _cell()
    save_cell(tmp_path, cell)
    loaded = load_cell(tmp_path, "cell_test")
    assert loaded is not None
    assert loaded.cell_id == "cell_test"
    assert loaded.backend == "local-sim"
    assert [c.cell_id for c in list_cells(tmp_path)] == ["cell_test"]
    assert resolve_cell(tmp_path, "latest") is not None
    assert resolve_cell(tmp_path, "latest").cell_id == "cell_test"  # type: ignore[union-attr]


def test_new_cell_id_unique_prefix() -> None:
    assert new_cell_id("seed").startswith("cell_")
