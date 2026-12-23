"""A local, versioned registry of benchmark suites.

Teams accumulate suites — mined ones, security packs, hand-written ones. The
registry gives each a stable ``name@version`` reference with metadata, so results
can cite exactly which benchmark produced them and older versions stay pinned.

Backed by a single JSON file; no hosted service.
"""

from __future__ import annotations

import json
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

import yaml

from codetrials.benchmark.models import BenchmarkEntry
from codetrials.benchmark.persistence import exclusive_update, replace_text

_VERSION_PARTS = 3


class BenchmarkRegistry:
    def __init__(self, root: Path) -> None:
        self.path = root / ".codetrials" / "benchmarks" / "registry.json"
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def _load(self) -> list[BenchmarkEntry]:
        if not self.path.is_file():
            return []
        raw: object = json.loads(self.path.read_text(encoding="utf-8"))
        if not isinstance(raw, list):
            raise ValueError("Expected a benchmark registry array")
        entries: list[BenchmarkEntry] = []
        for item in cast("list[object]", raw):
            if isinstance(item, dict):
                record = cast("dict[str, object]", item)
                if not (
                    isinstance(record.get("name"), str)
                    and _valid_version(str(record.get("version", "")))
                    and isinstance(record.get("suite_path"), str)
                ):
                    raise ValueError("Malformed benchmark registry entry")
                entries.append(
                    BenchmarkEntry(
                        name=str(record.get("name", "")),
                        version=str(record.get("version", "")),
                        description=str(record.get("description", "")),
                        tags=tuple(_str_list(record.get("tags"))),
                        suite_path=str(record.get("suite_path", "")),
                        task_count=int(cast("int", record.get("task_count", 0))),
                        registered_at=str(record.get("registered_at", "")),
                    )
                )
            else:
                raise ValueError("Malformed benchmark registry entry")
        return entries

    def _save(self, entries: list[BenchmarkEntry]) -> None:
        payload = [asdict(entry) for entry in entries]
        replace_text(self.path, json.dumps(payload, indent=2) + "\n")

    def register(
        self,
        name: str,
        version: str,
        suite_path: Path,
        *,
        description: str = "",
        tags: tuple[str, ...] = (),
    ) -> BenchmarkEntry:
        """Register a suite file under ``name@version``.

        Raises if that exact name+version already exists.
        """
        if not _valid_version(version):
            raise ValueError(f"version {version!r} must look like 1.0 or 1.2.3")
        with exclusive_update(self.path):
            entries = self._load()
            if any(e.name == name and e.version == version for e in entries):
                raise ValueError(f"{name}@{version} is already registered")
            entry = BenchmarkEntry(
                name=name,
                version=version,
                description=description,
                tags=tags,
                suite_path=str(suite_path),
                task_count=count_tasks(suite_path),
                registered_at=datetime.now(UTC).isoformat(),
            )
            entries.append(entry)
            self._save(entries)
            return entry

    def list_entries(self) -> tuple[BenchmarkEntry, ...]:
        return tuple(
            sorted(self._load(), key=lambda e: (e.name, _version_key(e.version)))
        )

    def versions(self, name: str) -> tuple[BenchmarkEntry, ...]:
        return tuple(
            sorted(
                (e for e in self._load() if e.name == name),
                key=lambda e: _version_key(e.version),
            )
        )

    def get(self, name: str, version: str | None = None) -> BenchmarkEntry | None:
        matches = self.versions(name)
        if not matches:
            return None
        if version is None:
            return matches[-1]  # highest version
        for entry in matches:
            if entry.version == version:
                return entry
        return None

    def remove(self, name: str, version: str | None = None) -> int:
        with exclusive_update(self.path):
            entries = self._load()
            if version is None:
                kept = [e for e in entries if e.name != name]
            else:
                kept = [e for e in entries if not (e.name == name and e.version == version)]
            removed = len(entries) - len(kept)
            if removed:
                self._save(kept)
            return removed


def count_tasks(suite_path: Path) -> int:
    """Count the tasks declared in a suite YAML file."""
    try:
        document = yaml.safe_load(suite_path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError):
        return 0
    if not isinstance(document, dict):
        return 0
    tasks = cast("dict[str, object]", document).get("tasks", [])
    return len(cast("list[object]", tasks)) if isinstance(tasks, list) else 0


def _valid_version(version: str) -> bool:
    parts = version.split(".")
    return 1 < len(parts) <= _VERSION_PARTS and all(part.isdigit() for part in parts)


def _version_key(version: str) -> tuple[int, ...]:
    try:
        return tuple(int(part) for part in version.split("."))
    except ValueError:
        return (0,)


def _str_list(value: object) -> list[str]:
    if not isinstance(value, list):
        return []
    return [str(item) for item in cast("list[object]", value)]
