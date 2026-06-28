"""Tests for the local-container backend and container config (Phase 7)."""

from __future__ import annotations

from pathlib import Path

from codetrials.kernel.backends.availability import backend_availability
from codetrials.kernel.backends.registry import get_backend
from codetrials.kernel.containers import (
    build_container_config,
    detect_runtime,
    mounts_docker_socket,
    mounts_host_home,
    runtime_available,
)
from codetrials.kernel.policy import compile_policy
from codetrials.kernel.store import load_artifact


def test_container_config_disables_network_by_default(tmp_path: Path) -> None:
    policy = compile_policy(tmp_path, "startup")
    config = build_container_config(tmp_path, policy)
    assert config.network_disabled
    assert "--network" in config.args
    assert "none" in config.args


def test_container_config_scopes_workspace_and_limits(tmp_path: Path) -> None:
    policy = compile_policy(tmp_path, "startup")
    config = build_container_config(tmp_path, policy)
    assert any(":/workspace:rw" in a for a in config.args)
    assert "--memory" in config.args
    assert "--pids-limit" in config.args
    assert "--workdir" in config.args


def test_container_config_never_mounts_home_or_socket(tmp_path: Path) -> None:
    policy = compile_policy(tmp_path, "startup")
    config = build_container_config(tmp_path, policy)
    assert not mounts_host_home(config)
    assert not mounts_docker_socket(config)


def test_secret_env_not_passed_by_default(tmp_path: Path) -> None:
    policy = compile_policy(tmp_path, "startup")
    config = build_container_config(tmp_path, policy)
    # No TOKEN/KEY/SECRET names are forwarded.
    assert all("TOKEN" not in n and "SECRET" not in n for n in config.passed_env)
    assert "CI" in config.passed_env


def test_allow_network_flag(tmp_path: Path) -> None:
    policy = compile_policy(tmp_path, "open-source")
    config = build_container_config(tmp_path, policy, allow_network=True)
    assert not config.network_disabled


def test_backend_records_container_config(tmp_path: Path) -> None:
    (tmp_path / ".codetrials" / "kernel").mkdir(parents=True)
    backend = get_backend("local-container")
    availability = backend_availability("local-container")
    if not availability.available:
        # Backend should raise a friendly error when no runtime is present.
        import pytest

        from codetrials.kernel.backends.base import ExecutionCellSpec

        spec = ExecutionCellSpec(
            repo_root=tmp_path, workspace_root=tmp_path,
            policy=compile_policy(tmp_path), backend="local-container",
            runtime_session_id="s", intent="i",
        )
        with pytest.raises(RuntimeError):
            backend.create_cell(spec)
        return
    from codetrials.kernel.backends.base import ExecutionCellSpec

    spec = ExecutionCellSpec(
        repo_root=tmp_path, workspace_root=tmp_path,
        policy=compile_policy(tmp_path), backend="local-container",
        runtime_session_id="s", intent="i",
    )
    cell = backend.create_cell(spec)
    config = load_artifact(tmp_path, cell.cell_id, "container-config.json")
    assert isinstance(config, dict)
    assert config["network_disabled"] is True


def test_runtime_detection_is_friendly() -> None:
    runtime = detect_runtime()
    assert runtime in (None, "docker", "podman")
    # runtime_available must never raise even with no runtime.
    assert runtime_available(runtime) in (True, False)
