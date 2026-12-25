"""Managed storage for the Signal Exchange (``.codetrials/signals``).

Mirrors the exchange store: latest-pointer artifacts under ``latest/`` plus record-kind directories.
Writes are atomic (temp file + rename), paths are contained beneath the managed root, and symlinked
outputs are rejected. Public-safe projections only — no raw tokens, endpoint URLs, source, diffs,
prompts, identities, or secrets.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import cast

RECORD_KINDS: tuple[str, ...] = (
    "config",
    "transmitter",
    "streams",
    "events",
    "delivery",
    "receiver",
    "decisions",
    "impact",
    "journal",
    "reports",
    "metrics",
    "demo",
)


def base_dir(repo_root: Path) -> Path:
    return repo_root / ".codetrials" / "signals"


def latest_dir(repo_root: Path) -> Path:
    return base_dir(repo_root) / "latest"


def init_layout(repo_root: Path) -> Path:
    base = base_dir(repo_root)
    (base / "latest").mkdir(parents=True, exist_ok=True)
    for kind in RECORD_KINDS:
        (base / kind).mkdir(parents=True, exist_ok=True)
    return base


def is_initialized(repo_root: Path) -> bool:
    return latest_dir(repo_root).is_dir()


def contained_path(root: Path, candidate: Path) -> Path:
    """Resolve an output path that must stay below ``root`` and must not traverse symlinks."""
    resolved_root = root.resolve()
    resolved = candidate.resolve(strict=False)
    if not resolved.is_relative_to(resolved_root):
        raise ValueError(f"{candidate}: path escapes managed signals root")
    for parent in resolved.parents:
        if parent == resolved_root:
            break
        if parent.exists() and parent.is_symlink():
            raise ValueError(f"{candidate}: symlink parent is not allowed")
    if resolved.exists() and resolved.is_symlink():
        raise ValueError(f"{candidate}: symlink outputs are not allowed")
    return resolved


def _atomic_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)


def save_latest(repo_root: Path, name: str, payload: object) -> Path:
    base = base_dir(repo_root)
    path = contained_path(base, latest_dir(repo_root) / name)
    if name.endswith((".yaml", ".yml", ".jsonl", ".md", ".html", ".jwt", ".txt")) and isinstance(
        payload, str):
        _atomic_write(path, payload)
    else:
        _atomic_write(path, json.dumps(payload, indent=2, sort_keys=True) + "\n")
    return path


def load_latest(repo_root: Path, name: str) -> object | None:
    path = latest_dir(repo_root) / name
    if not path.is_file():
        return None
    if name.endswith((".yaml", ".yml", ".jsonl", ".md", ".html", ".jwt", ".txt")):
        return path.read_text(encoding="utf-8")
    return json.loads(path.read_text(encoding="utf-8"))


def latest_dict(repo_root: Path, name: str) -> dict[str, object] | None:
    payload = load_latest(repo_root, name)
    return cast("dict[str, object]", payload) if isinstance(payload, dict) else None


def save_record(repo_root: Path, kind: str, key: str, payload: object) -> Path:
    base = base_dir(repo_root)
    directory = base / kind
    path = contained_path(base, directory / f"{key}.json")
    _atomic_write(path, json.dumps(payload, indent=2, sort_keys=True) + "\n")
    return path


def list_records(repo_root: Path, kind: str) -> list[str]:
    directory = base_dir(repo_root) / kind
    if not directory.is_dir():
        return []
    return sorted(p.stem for p in directory.glob("*.json"))


def status_summary(repo_root: Path) -> dict[str, object]:
    summary: dict[str, object] = {"initialized": is_initialized(repo_root)}
    for kind in RECORD_KINDS:
        directory = base_dir(repo_root) / kind
        summary[kind] = len(list(directory.glob("*.json"))) if directory.is_dir() else 0
    return summary


def clean(repo_root: Path, *, confirm: bool) -> list[str]:
    base = base_dir(repo_root)
    if not base.is_dir():
        return []
    targets = [p.name for p in sorted(base.iterdir())]
    if confirm:
        shutil.rmtree(base)
    return targets


def doctor(repo_root: Path) -> dict[str, object]:
    """Diagnose a signals workspace: initialized, config present, and directory health."""
    initialized = is_initialized(repo_root)
    config_present = (latest_dir(repo_root) / "config.yaml").is_file()
    checks = [
        {"name": "storage initialized", "present": initialized, "required": True},
        {"name": "config present", "present": config_present, "required": False},
    ]
    missing_required = sum(1 for c in checks if c["required"] and not c["present"])
    return {
        "initialized": initialized,
        "state": "ready" if initialized and not missing_required else "insufficient",
        "config_present": config_present,
        "checks": checks,
    }
