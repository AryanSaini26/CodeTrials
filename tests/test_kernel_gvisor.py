"""Tests for the gVisor backend (Phase 9). Skip-safe when runsc is unavailable."""

from __future__ import annotations

from pathlib import Path

import pytest

from codetrials.kernel.backends.availability import backend_availability
from codetrials.kernel.backends.base import ExecutionCellSpec
from codetrials.kernel.backends.gvisor import (
    GvisorBackend,
    gvisor_instructions_markdown,
    runsc_available,
)
from codetrials.kernel.policy import compile_policy
from codetrials.kernel.store import load_artifact


def test_availability_detected() -> None:
    avail = backend_availability("gvisor-runsc")
    assert avail.backend_id == "gvisor-runsc"
    if runsc_available():
        assert avail.status == "experimental"
    else:
        assert avail.status == "unavailable"
        assert avail.setup_instructions


def test_instructions_doc_generates() -> None:
    md = gvisor_instructions_markdown()
    assert md.startswith("# gVisor (runsc) backend")
    assert "experimental" in md
    assert "Limitations" in md


@pytest.mark.skipif(not runsc_available(), reason="runsc not installed")
def test_gvisor_run_when_available(tmp_path: Path) -> None:
    (tmp_path / ".codetrials" / "kernel").mkdir(parents=True)
    backend = GvisorBackend()
    spec = ExecutionCellSpec(
        repo_root=tmp_path, workspace_root=tmp_path, policy=compile_policy(tmp_path),
        backend="gvisor-runsc", runtime_session_id="s", intent="i",
    )
    cell = backend.create_cell(spec)
    config = load_artifact(tmp_path, cell.cell_id, "container-config.json")
    assert isinstance(config, dict)
    assert "runsc" in config["args"]


def test_gvisor_unavailable_raises_friendly(tmp_path: Path) -> None:
    if runsc_available():
        pytest.skip("runsc available; unavailability path not exercised")
    (tmp_path / ".codetrials" / "kernel").mkdir(parents=True)
    backend = GvisorBackend()
    spec = ExecutionCellSpec(
        repo_root=tmp_path, workspace_root=tmp_path, policy=compile_policy(tmp_path),
        backend="gvisor-runsc", runtime_session_id="s", intent="i",
    )
    with pytest.raises(RuntimeError):
        backend.create_cell(spec)
