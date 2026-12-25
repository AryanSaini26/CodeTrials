"""Backup, restore, and disaster recovery for self-hosted pilots.

Backs up CodeTrials metadata (databases, configs, policy packs, the active
policy) with a hashed manifest for integrity verification. Raw secrets are not
backed up (auth config stores only env-var names). Restore supports a dry-run.
"""

from __future__ import annotations

import hashlib
import json
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import cast

_MANIFEST = "codetrials-backup-manifest.json"
BACKUP_VERSION = "codetrials-backup/0.1"

# Files/dirs included if present. These hold metadata, not raw secrets.
_INCLUDE_FILES = (
    ".codetrials/codetrials.db",
    ".codetrials/billing.db",
    ".codetrials/billing.json",
    ".codetrials/retention.json",
    ".codetrials/alerts.json",
    ".codetrials/auth.yaml",
    ".codetrials/integrations.json",
    ".codetrials/fundraising.json",
    ".codetrials/agent-inventory.json",
    ".codetrials/active-policy-pack.txt",
    ".codetrials/audit-log.db",
    ".codetrials/collaboration.db",
    "codetrials.policy.yaml",
)
_INCLUDE_DIRS = ("policy-packs", "docs/security")


@dataclass(frozen=True, slots=True)
class BackupEntry:
    path: str
    sha256: str
    size: int


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _collect(repo_root: Path) -> list[Path]:
    paths: list[Path] = []
    for rel in _INCLUDE_FILES:
        candidate = repo_root / rel
        if candidate.is_file():
            paths.append(candidate)
    for rel in _INCLUDE_DIRS:
        base = repo_root / rel
        if base.is_dir():
            paths.extend(p for p in base.rglob("*") if p.is_file())
    return paths


def create_backup(repo_root: Path, out_path: Path) -> tuple[Path, list[BackupEntry]]:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    entries: list[BackupEntry] = []
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in _collect(repo_root):
            rel = path.relative_to(repo_root).as_posix()
            data = path.read_bytes()
            archive.writestr(rel, data)
            entries.append(BackupEntry(rel, _sha256_bytes(data), len(data)))
        manifest = {
            "schema": BACKUP_VERSION,
            "entries": [
                {"path": e.path, "sha256": e.sha256, "size": e.size} for e in entries
            ],
            "note": "Metadata only. Raw secrets are not included.",
        }
        archive.writestr(_MANIFEST, json.dumps(manifest, indent=2))
    return out_path, entries


def verify_backup(backup_path: Path) -> tuple[bool, list[str]]:
    problems: list[str] = []
    with zipfile.ZipFile(backup_path) as archive:
        names = set(archive.namelist())
        if _MANIFEST not in names:
            return False, ["missing backup manifest"]
        manifest = cast("dict[str, object]", json.loads(archive.read(_MANIFEST).decode("utf-8")))
        entries = manifest.get("entries", [])
        if not isinstance(entries, list):
            return False, ["malformed manifest entries"]
        for item in cast("list[object]", entries):
            if not isinstance(item, dict):
                continue
            raw = cast("dict[str, object]", item)
            path = str(raw.get("path", ""))
            expected = str(raw.get("sha256", ""))
            if path not in names:
                problems.append(f"missing file: {path}")
                continue
            actual = _sha256_bytes(archive.read(path))
            if actual != expected:
                problems.append(f"hash mismatch: {path}")
    return (not problems), problems


def restore_backup(
    backup_path: Path, repo_root: Path, *, dry_run: bool = False, overwrite: bool = False
) -> list[str]:
    ok, problems = verify_backup(backup_path)
    if not ok:
        raise ValueError(f"backup failed verification: {'; '.join(problems)}")
    restored: list[str] = []
    with zipfile.ZipFile(backup_path) as archive:
        for name in archive.namelist():
            if name == _MANIFEST:
                continue
            target = repo_root / name
            if target.exists() and not overwrite and not dry_run:
                restored.append(f"skipped (exists): {name}")
                continue
            if dry_run:
                restored.append(f"would restore: {name}")
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(archive.read(name))
            restored.append(f"restored: {name}")
    return restored
