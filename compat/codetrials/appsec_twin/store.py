"""Local persistence for the AppSec Digital Twin (under ``.codetrials/appsec-twin``).

Twin artifacts (surface, route/auth/data models, manifest, policy) live under a ``latest``
working directory; named twins, and the validation campaigns/runs/proofs/regression-packs
indexes, get their own subdirectories. Nothing here writes raw source, paths, env, or
secrets — callers pass public-safe projections; private detail goes only to ``private``.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

LATEST_FILES: tuple[str, ...] = (
    "surface.json",
    "route-model.json",
    "auth-model.json",
    "data-model.json",
    "service-model.json",
    "twin-manifest.json",
)

SUBDIRS: tuple[str, ...] = (
    "twins",
    "campaigns",
    "runs",
    "proofs",
    "regression-packs",
)


def twin_dir(repo_root: Path) -> Path:
    return repo_root / ".codetrials" / "appsec-twin"


def latest_dir(repo_root: Path) -> Path:
    return twin_dir(repo_root) / "latest"


def init_layout(repo_root: Path) -> Path:
    base = twin_dir(repo_root)
    (base / "latest" / "reports").mkdir(parents=True, exist_ok=True)
    (base / "latest" / "private").mkdir(parents=True, exist_ok=True)
    for name in SUBDIRS:
        (base / name).mkdir(parents=True, exist_ok=True)
    return base


def is_initialized(repo_root: Path) -> bool:
    return twin_dir(repo_root).is_dir()


def save_latest(repo_root: Path, name: str, payload: object) -> Path:
    path = latest_dir(repo_root) / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return path


def load_latest(repo_root: Path, name: str) -> object | None:
    path = latest_dir(repo_root) / name
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def save_latest_text(repo_root: Path, name: str, text: str) -> Path:
    path = latest_dir(repo_root) / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def save_private(repo_root: Path, name: str, payload: object) -> Path:
    path = latest_dir(repo_root) / "private" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return path


def load_private(repo_root: Path, name: str) -> object | None:
    path = latest_dir(repo_root) / "private" / name
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def status_summary(repo_root: Path) -> dict[str, object]:
    summary: dict[str, object] = {}
    for name in LATEST_FILES:
        summary[name] = (latest_dir(repo_root) / name).is_file()
    for name in SUBDIRS:
        directory = twin_dir(repo_root) / name
        summary[name] = (
            len(list(directory.glob("*"))) if directory.is_dir() else 0
        )
    return summary


def clean(repo_root: Path, *, confirm: bool) -> list[str]:
    base = twin_dir(repo_root)
    if not base.is_dir():
        return []
    targets = [p.name for p in sorted(base.iterdir())]
    if confirm:
        shutil.rmtree(base)
    return targets


def repo_ref_hash(repo_root: Path) -> str:
    import hashlib

    return hashlib.sha256(str(repo_root.resolve()).encode("utf-8")).hexdigest()
