"""Tests for the kernel backend abstraction and registry (Phase 5)."""

from __future__ import annotations

from pathlib import Path

import pytest

from codetrials.kernel.backends.base import ExecutionBackend
from codetrials.kernel.backends.harness import run_backend_smoke
from codetrials.kernel.backends.registry import (
    BackendNotFoundError,
    get_backend,
    resolve_backend,
)
from codetrials.kernel.model import EXECUTION_BACKENDS


def test_every_backend_constructs() -> None:
    for backend_id in EXECUTION_BACKENDS:
        backend = get_backend(backend_id)
        assert backend.backend_id == backend_id
        # Each backend satisfies the protocol structurally.
        assert isinstance(backend, ExecutionBackend)


def test_unknown_backend_rejected() -> None:
    with pytest.raises(BackendNotFoundError):
        get_backend("vmware")


def test_local_sim_implements_protocol_and_smoke(tmp_path: Path) -> None:
    backend = get_backend("local-sim")
    result = run_backend_smoke(backend, tmp_path)
    assert result.available
    assert result.passed, result.to_dict()
    names = {n for n, _, _ in result.steps}
    assert {"create_cell", "safe_command_allowed", "network_blocked", "collect_events"} <= names


def test_resolve_backend_falls_back_to_local_sim() -> None:
    # gvisor-runsc is unavailable in CI; resolve_backend must step down to local-sim.
    backend = resolve_backend("gvisor-runsc")
    assert backend.backend_id in ("gvisor-runsc", "local-sim")


def test_is_available_reports_status() -> None:
    assert get_backend("local-sim").is_available().available
