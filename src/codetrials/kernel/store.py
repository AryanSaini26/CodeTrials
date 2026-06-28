"""Local persistence for execution cells and their artifacts (under ``.codetrials/kernel``).

Cells, manifests, events, and reports are stored as JSON keyed by ``cell_id``. A
``latest.json`` pointer tracks the most recently created cell, mirroring the context
firewall store. Nothing here writes raw paths, payloads, or secrets — callers pass
public-safe projections.
"""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from codetrials.kernel.model import ExecutionCell


def kernel_dir(repo_root: Path) -> Path:
    return repo_root / ".codetrials" / "kernel"


def _cells_dir(repo_root: Path) -> Path:
    return kernel_dir(repo_root) / "cells"


def _cell_path(repo_root: Path, cell_id: str) -> Path:
    return _cells_dir(repo_root) / f"{cell_id}.json"


def _latest_path(repo_root: Path) -> Path:
    return kernel_dir(repo_root) / "latest.json"


def new_cell_id(seed: str) -> str:
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S")
    digest = hashlib.sha256(f"{seed}:{stamp}".encode()).hexdigest()[:12]
    return f"cell_{digest}"


def save_cell(repo_root: Path, cell: ExecutionCell) -> Path:
    path = _cell_path(repo_root, cell.cell_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(cell.to_dict(), indent=2) + "\n", encoding="utf-8")
    _latest_path(repo_root).parent.mkdir(parents=True, exist_ok=True)
    _latest_path(repo_root).write_text(
        json.dumps({"cell_id": cell.cell_id}) + "\n", encoding="utf-8"
    )
    return path


def _cell_from_dict(item: dict[str, object]) -> ExecutionCell:
    return ExecutionCell(
        cell_id=str(item["cell_id"]),
        repo_ref_hash=str(item["repo_ref_hash"]),
        runtime_session_id=str(item["runtime_session_id"]),
        intent_hash=str(item["intent_hash"]),
        policy_hash=str(item["policy_hash"]),
        backend=str(item["backend"]),
        workspace_root=str(item["workspace_root"]),
        created_at=str(item["created_at"]),
        status=str(item.get("status", "created")),
        network_mode=str(item.get("network_mode", "deny")),
        secret_mode=str(item.get("secret_mode", "deny")),
        filesystem_mode=str(item.get("filesystem_mode", "workspace_scoped")),
        public_safe=bool(item.get("public_safe", True)),
    )


def load_cell(repo_root: Path, cell_id: str) -> ExecutionCell | None:
    path = _cell_path(repo_root, cell_id)
    if not path.is_file():
        return None
    raw = cast("dict[str, object]", json.loads(path.read_text(encoding="utf-8")))
    return _cell_from_dict(raw)


def list_cells(repo_root: Path) -> list[ExecutionCell]:
    cells_dir = _cells_dir(repo_root)
    if not cells_dir.is_dir():
        return []
    cells: list[ExecutionCell] = []
    for path in sorted(cells_dir.glob("cell_*.json")):
        raw = cast("dict[str, object]", json.loads(path.read_text(encoding="utf-8")))
        cells.append(_cell_from_dict(raw))
    return cells


def latest_cell_id(repo_root: Path) -> str | None:
    path = _latest_path(repo_root)
    if not path.is_file():
        return None
    raw = cast("dict[str, object]", json.loads(path.read_text(encoding="utf-8")))
    cell_id = raw.get("cell_id")
    return str(cell_id) if cell_id else None


def resolve_cell(repo_root: Path, ref: str) -> ExecutionCell | None:
    """Resolve a cell by id or the literal ``latest``."""
    cell_id = latest_cell_id(repo_root) if ref == "latest" else ref
    if cell_id is None:
        return None
    return load_cell(repo_root, cell_id)


def artifact_dir(repo_root: Path, cell_id: str) -> Path:
    path = kernel_dir(repo_root) / cell_id
    path.mkdir(parents=True, exist_ok=True)
    return path


def save_artifact(repo_root: Path, cell_id: str, name: str, payload: object) -> Path:
    path = artifact_dir(repo_root, cell_id) / name
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return path


def load_artifact(repo_root: Path, cell_id: str, name: str) -> object | None:
    path = artifact_dir(repo_root, cell_id) / name
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))
