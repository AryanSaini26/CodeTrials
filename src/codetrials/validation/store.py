"""Local persistence for the Validation Lab (under ``.codetrials/validation``).

Campaigns, runs, proofs, and regression packs are stored as JSON keyed by id, with ``latest``
pointers, mirroring the kernel and remediation stores. Public-safe projections only.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

KINDS: tuple[str, ...] = ("campaigns", "runs", "proofs", "regression-packs", "schedules")


def validation_dir(repo_root: Path) -> Path:
    return repo_root / ".codetrials" / "validation"


def init_layout(repo_root: Path) -> Path:
    base = validation_dir(repo_root)
    for kind in KINDS:
        (base / kind).mkdir(parents=True, exist_ok=True)
    return base


def _kind_dir(repo_root: Path, kind: str) -> Path:
    path = validation_dir(repo_root) / kind
    path.mkdir(parents=True, exist_ok=True)
    return path


def save_record(repo_root: Path, kind: str, key: str, payload: object) -> Path:
    path = _kind_dir(repo_root, kind) / f"{key}.json"
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    (_kind_dir(repo_root, kind) / "latest.json").write_text(
        json.dumps({"key": key}) + "\n", encoding="utf-8"
    )
    return path


def load_record(repo_root: Path, kind: str, key: str) -> object | None:
    if key == "latest":
        resolved = latest_key(repo_root, kind)
        if resolved is None:
            return None
        key = resolved
    path = _kind_dir(repo_root, kind) / f"{key}.json"
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def list_records(repo_root: Path, kind: str) -> list[object]:
    directory = validation_dir(repo_root) / kind
    if not directory.is_dir():
        return []
    records: list[object] = []
    for path in sorted(directory.glob("*.json")):
        if path.name == "latest.json":
            continue
        records.append(json.loads(path.read_text(encoding="utf-8")))
    return records


def latest_key(repo_root: Path, kind: str) -> str | None:
    path = validation_dir(repo_root) / kind / "latest.json"
    if not path.is_file():
        return None
    raw = cast("dict[str, object]", json.loads(path.read_text(encoding="utf-8")))
    key = raw.get("key")
    return str(key) if key else None
