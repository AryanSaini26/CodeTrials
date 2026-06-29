"""Tests for service composition and twin manifest (Phase 7)."""

from __future__ import annotations

from pathlib import Path

import pytest

from codetrials.appsec_twin.compose import (
    TwinRunError,
    build_twin_manifest,
    compose_twin,
    run_twin,
    stop_twin,
    twin_policy_yaml,
)
from codetrials.appsec_twin.model import twin_manifest_from_dict
from codetrials.appsec_twin.store import init_layout, save_latest
from codetrials.kernel.containers import runtime_available

_FIX = Path(__file__).resolve().parents[1] / "fixtures" / "appsec"


def _discovered_repo(tmp_path: Path) -> Path:
    init_layout(tmp_path)
    from codetrials.appsec_twin.auth import infer_auth_model
    from codetrials.appsec_twin.data import infer_data_model
    from codetrials.appsec_twin.discover import discover_surface

    save_latest(tmp_path, "surface.json", discover_surface(_FIX / "fastapi-app").to_dict())
    save_latest(tmp_path, "auth-model.json", infer_auth_model(_FIX / "fastapi-app").to_dict())
    save_latest(tmp_path, "data-model.json", infer_data_model(_FIX / "fastapi-app").to_dict())
    return tmp_path


def test_manifest_built(tmp_path: Path) -> None:
    repo = _discovered_repo(tmp_path)
    manifest = build_twin_manifest(repo)
    manifest.validate()
    assert manifest.backend == "local-sim"
    assert manifest.routes_hash and manifest.auth_model_hash and manifest.data_model_hash
    assert not manifest.limitations  # all models present


def test_manifest_limitations_without_models(tmp_path: Path) -> None:
    init_layout(tmp_path)
    manifest = build_twin_manifest(tmp_path)
    assert "surface not discovered" in manifest.limitations


def test_compose_writes_policy(tmp_path: Path) -> None:
    repo = _discovered_repo(tmp_path)
    compose_twin(repo)
    policy = (repo / ".codetrials" / "appsec-twin" / "latest" / "twin-policy.yaml")
    assert policy.is_file()
    assert "non_harmful_payloads_only" in policy.read_text(encoding="utf-8")


def test_local_sim_runs_everywhere(tmp_path: Path) -> None:
    repo = _discovered_repo(tmp_path)
    manifest = run_twin(repo, "local-sim")
    assert manifest.status == "running"
    stopped = stop_twin(repo)
    assert stopped is not None and stopped.status == "stopped"


def test_container_backend_skip_safe(tmp_path: Path) -> None:
    repo = _discovered_repo(tmp_path)
    if runtime_available():
        manifest = run_twin(repo, "local-container")
        assert manifest.status == "running"
    else:
        with pytest.raises(TwinRunError):
            run_twin(repo, "local-container")


def test_manifest_public_safe_and_roundtrip(tmp_path: Path) -> None:
    repo = _discovered_repo(tmp_path)
    manifest = build_twin_manifest(repo)
    assert "fastapi-app" not in str(manifest.to_public_dict())
    assert twin_manifest_from_dict(manifest.to_dict()).to_dict() == manifest.to_dict()


def test_policy_yaml() -> None:
    assert "local_twin_only" in twin_policy_yaml()
