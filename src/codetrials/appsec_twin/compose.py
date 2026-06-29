"""Service composition and twin manifest.

Composes the discovered surface, auth model, data model, seed data, and twin policy into a
runnable-or-simulated twin manifest, and runs/stops the twin on a backend. ``local-sim``
works everywhere as a deterministic simulation (no real server); container backends require
a runtime and degrade with a friendly error. Manifests are public-safe.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import yaml

from codetrials.appsec_twin.model import TwinManifest
from codetrials.appsec_twin.store import (
    init_layout,
    latest_dir,
    load_latest,
    repo_ref_hash,
    save_latest,
    save_latest_text,
)


def _hash(payload: object) -> str:
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


_DEFAULT_POLICY = {
    "version": "1.0",
    "mode": "enforce",
    "network": {"default": "deny"},
    "secrets": {"default": "deny"},
    "validation": {
        "non_harmful_payloads_only": True,
        "local_twin_only": True,
        "no_third_party_targets": True,
    },
}


def twin_policy_yaml() -> str:
    return yaml.safe_dump(_DEFAULT_POLICY, sort_keys=False)


def build_twin_manifest(repo_root: Path, backend: str = "local-sim") -> TwinManifest:
    surface = load_latest(repo_root, "surface.json")
    auth_model = load_latest(repo_root, "auth-model.json")
    data_model = load_latest(repo_root, "data-model.json")
    seed = load_latest(repo_root, "seed-data.json")
    limitations: list[str] = []
    if surface is None:
        limitations.append("surface not discovered")
    if auth_model is None:
        limitations.append("auth model not inferred")
    if data_model is None:
        limitations.append("data model not inferred")
    twin_id = f"twin_{repo_ref_hash(repo_root)[:12]}"
    manifest = TwinManifest(
        twin_id=twin_id,
        repo_ref_hash=repo_ref_hash(repo_root),
        backend=backend,
        services=("app",),
        routes_hash=_hash(surface),
        auth_model_hash=_hash(auth_model),
        data_model_hash=_hash(data_model),
        seed_data_hash=_hash(seed),
        policy_hash=hashlib.sha256(twin_policy_yaml().encode("utf-8")).hexdigest(),
        limitations=tuple(limitations),
    )
    manifest.validate()
    return manifest


class TwinRunError(RuntimeError):
    pass


def compose_twin(repo_root: Path, backend: str = "local-sim") -> TwinManifest:
    init_layout(repo_root)
    manifest = build_twin_manifest(repo_root, backend)
    save_latest(repo_root, "twin-manifest.json", manifest.to_dict())
    save_latest_text(repo_root, "twin-policy.yaml", twin_policy_yaml())
    return manifest


def _backend_available(backend: str) -> bool:
    if backend == "local-sim":
        return True
    from codetrials.kernel.containers import runtime_available

    return runtime_available()


def run_twin(repo_root: Path, backend: str = "local-sim") -> TwinManifest:
    if not _backend_available(backend):
        raise TwinRunError(
            f"{backend} unavailable: no container runtime found. "
            "Install Docker/Podman, or use --backend local-sim."
        )
    manifest = compose_twin(repo_root, backend)
    from dataclasses import replace

    running = replace(manifest, status="running")
    save_latest(repo_root, "twin-manifest.json", running.to_dict())
    return running


def stop_twin(repo_root: Path) -> TwinManifest | None:
    from codetrials.appsec_twin.model import twin_manifest_from_dict

    record = load_latest(repo_root, "twin-manifest.json")
    if not isinstance(record, dict):
        return None
    from dataclasses import replace
    from typing import cast

    manifest = twin_manifest_from_dict(cast("dict[str, object]", record))
    stopped = replace(manifest, status="stopped")
    save_latest(repo_root, "twin-manifest.json", stopped.to_dict())
    return stopped


def twin_workdir(repo_root: Path) -> Path:
    return latest_dir(repo_root)
