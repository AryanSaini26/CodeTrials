"""Contained, atomic, and completely deletable Memory Integrity workspace."""

from __future__ import annotations

import json
import shutil
import tempfile
from pathlib import Path

from codetrials.memory_integrity.config import (
    PROFILES,
    MemoryConfig,
    MemoryProfile,
    build_config,
)
from codetrials.memory_integrity.privacy import assert_public_artifact, check_public_tree

DIRECTORIES = (
    "config",
    "private",
    "objects",
    "origins",
    "provenance",
    "authority",
    "temporal",
    "causal",
    "writes",
    "retrieval",
    "contexts",
    "transactions",
    "sharing",
    "monitoring",
    "incidents",
    "repair",
    "forgetting",
    "influence",
    "adapters",
    "interoperability",
    "benchmarks",
    "reports",
    "demo",
    "latest",
)


class MemoryWorkspace:
    def __init__(self, repo_root: Path) -> None:
        self.repo_root = repo_root.resolve()
        self.root = self.repo_root / ".codetrials" / "memory"

    def init(self, profile: MemoryProfile = "fixture") -> dict[str, object]:
        if profile not in PROFILES:
            raise ValueError(f"unsupported memory profile: {profile}")
        self._assert_root_safe()
        for directory in DIRECTORIES:
            self.safe_child(directory).mkdir(parents=True, exist_ok=True)
        self._private_gitignore()
        config_path = self.safe_child("config/memory.json")
        if not config_path.exists():
            self.write_public_json(
                "config/memory.json", build_config(profile).model_dump(mode="json")
            )
        return self.status()

    def load_config(self) -> MemoryConfig:
        path = self.safe_child("config/memory.json")
        if not path.is_file():
            raise ValueError("Memory Integrity workspace is not initialized")
        return MemoryConfig.model_validate_json(path.read_text(encoding="utf-8"))

    def status(self) -> dict[str, object]:
        present = [name for name in DIRECTORIES if self.safe_child(name).is_dir()]
        privacy = check_public_tree(self.root) if self.root.exists() else None
        return {
            "schema_version": "5.1",
            "initialized": self.root.is_dir(),
            "managed_workspace": "memory",
            "directories_present": present,
            "directories_missing": [name for name in DIRECTORIES if name not in present],
            "private_gitignore_present": self.safe_child("private/.gitignore").is_file(),
            "privacy_status": privacy.status if privacy else "not_initialized",
            "production_writes_enabled": False,
            "raw_content_persistence_enabled": False,
        }

    def doctor(self) -> list[dict[str, object]]:
        status = self.status()
        config_valid = False
        if status["initialized"]:
            try:
                self.load_config()
                config_valid = True
            except (OSError, ValueError):
                pass
        return [
            {"name": "workspace", "status": "ok" if status["initialized"] else "fail"},
            {
                "name": "managed_directories",
                "status": "ok" if not status["directories_missing"] else "fail",
            },
            {"name": "configuration", "status": "ok" if config_valid else "fail"},
            {
                "name": "private_gitignore",
                "status": "ok" if status["private_gitignore_present"] else "fail",
            },
            {
                "name": "public_privacy",
                "status": "ok" if status["privacy_status"] == "passed" else "fail",
            },
            {"name": "production_writes_disabled", "status": "ok"},
            {"name": "raw_content_persistence_disabled", "status": "ok"},
        ]

    def clean(self, *, dry_run: bool = False, confirm: bool = False) -> dict[str, object]:
        self._assert_root_safe()
        if dry_run or not confirm:
            return {
                "schema_version": "5.1",
                "decision": "dry_run" if dry_run else "skipped",
                "targets": [".codetrials/memory"],
                "complete_deletion": False,
                "reason_codes": ["MEMORY_CLEAN_CONFIRMATION_REQUIRED"],
            }
        if self.root.is_symlink():
            raise ValueError("managed Memory Integrity path is a symlink")
        if self.root.exists():
            if any(path.is_symlink() for path in self.root.rglob("*")):
                raise ValueError("managed Memory Integrity path includes a symlink")
            shutil.rmtree(self.root)
        return {
            "schema_version": "5.1",
            "decision": "cleaned",
            "targets": [".codetrials/memory"],
            "complete_deletion": True,
            "reason_codes": ["MEMORY_CLEAN_COMPLETED"],
        }

    def safe_child(self, relative: str | Path) -> Path:
        raw = Path(relative)
        if raw.is_absolute():
            raise ValueError("Memory Integrity path must be relative")
        current = self.root
        for part in raw.parts:
            current /= part
            if current.exists() and current.is_symlink():
                raise ValueError("Memory Integrity path includes a symlink")
        path = (self.root / raw).resolve(strict=False)
        if not path.is_relative_to(self.root.resolve(strict=False)):
            raise ValueError("Memory Integrity path escapes managed workspace")
        return path

    def resolve_output(self, output: Path) -> Path:
        candidate = (
            output.resolve(strict=False)
            if output.is_absolute()
            else (self.repo_root / output).resolve(strict=False)
        )
        if not candidate.is_relative_to(self.root.resolve(strict=False)):
            raise ValueError("output must be inside .codetrials/memory")
        return self.safe_child(candidate.relative_to(self.root.resolve(strict=False)))

    def write_public_json(self, relative: str, payload: object) -> Path:
        assert_public_artifact(payload, source=relative)
        path = self.safe_child(relative)
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", dir=path.parent, delete=False
        ) as handle:
            handle.write(json.dumps(payload, indent=2, sort_keys=True) + "\n")
            temporary = Path(handle.name)
        temporary.replace(path)
        return path

    def _assert_root_safe(self) -> None:
        parent = self.repo_root / ".codetrials"
        if parent.exists() and parent.is_symlink():
            raise ValueError("managed .codetrials path is a symlink")
        if self.root.exists() and self.root.is_symlink():
            raise ValueError("managed Memory Integrity path is a symlink")
        expected = (self.repo_root / ".codetrials" / "memory").resolve(strict=False)
        if self.root.resolve(strict=False) != expected:
            raise ValueError("managed Memory Integrity path is invalid")

    def _private_gitignore(self) -> None:
        private = self.safe_child("private")
        private.mkdir(parents=True, exist_ok=True)
        (private / ".gitignore").write_text("*\n!.gitignore\n", encoding="utf-8")
