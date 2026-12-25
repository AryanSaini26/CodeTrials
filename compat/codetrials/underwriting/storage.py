"""Managed local storage for CodeTrials v4.7 underwriting workspaces."""

from __future__ import annotations

import json
import re
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, cast

from pydantic import BaseModel, ConfigDict

from codetrials.underwriting.models import SCHEMA_VERSION, UnderwritingProfile, utc_now
from codetrials.underwriting.privacy import (
    assert_underwriting_public_artifact,
    check_underwriting_public_artifact_tree,
)

UNDERWRITING_DIRECTORIES: tuple[str, ...] = (
    "config",
    "private",
    "submissions",
    "exposure",
    "incidents",
    "evidence",
    "appetite",
    "recommendations",
    "conditions",
    "records",
    "portfolios",
    "scenarios",
    "covenants",
    "renewals",
    "claims",
    "network",
    "benchmarks",
    "partners",
    "reports",
    "demo",
    "latest",
)

UNDERWRITING_PROFILES: tuple[UnderwritingProfile, ...] = (
    "fixture",
    "vendor-readiness",
    "broker-review",
    "mga-review",
    "insurer-review",
    "reinsurer-review",
    "portfolio-analysis",
    "consortium-preview",
    "public-sample",
    "production-disabled-by-default",
)

_PARTICIPANT_ID = re.compile(r"^participant-[A-Za-z0-9_-]+$")


class UnderwritingConfig(BaseModel):
    """Strict source-free local underwriting config."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["4.7"] = SCHEMA_VERSION
    profile: UnderwritingProfile = "fixture"
    production_enabled: Literal[False] = False
    private_material_enabled: bool = False
    retention_days: int = 365
    created_at: str
    privacy: str = (
        "Underwriting private material stays local; production workflows are disabled by default"
    )

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(payload, source="underwriting-config.json")
        return payload


@dataclass(frozen=True, slots=True)
class UnderwritingStatus:
    """Source-free local underwriting workspace status."""

    initialized: bool
    root: str
    profile: str
    directories_present: tuple[str, ...]
    directories_missing: tuple[str, ...]
    private_gitignore_present: bool
    privacy_status: str
    production_enabled: bool
    reason_codes: tuple[str, ...]

    def to_public_dict(self) -> dict[str, object]:
        payload: dict[str, object] = {
            "schema_version": "4.7",
            "initialized": self.initialized,
            "workspace_root": self.root,
            "profile": self.profile,
            "directories_present": list(self.directories_present),
            "directories_missing": list(self.directories_missing),
            "private_gitignore_present": self.private_gitignore_present,
            "privacy_status": self.privacy_status,
            "production_enabled": self.production_enabled,
            "reason_codes": list(self.reason_codes),
            "privacy": "source-free underwriting workspace status",
        }
        assert_underwriting_public_artifact(payload, source="underwriting-status.json")
        return payload


class UnderwritingWorkspace:
    """Path-contained underwriting workspace under a repository root."""

    def __init__(self, repo_root: Path) -> None:
        self.repo_root = repo_root.resolve(strict=False)
        self.root = self.repo_root / ".codetrials" / "underwriting"

    def init(self, *, profile: UnderwritingProfile = "fixture") -> UnderwritingStatus:
        """Create the managed underwriting layout idempotently."""

        if profile not in UNDERWRITING_PROFILES:
            raise ValueError(f"unsupported underwriting profile: {profile}")
        for directory in UNDERWRITING_DIRECTORIES:
            self.safe_child(directory).mkdir(parents=True, exist_ok=True)
        self._write_private_gitignore()
        config = UnderwritingConfig(
            profile=profile,
            private_material_enabled=profile
            in {
                "vendor-readiness",
                "broker-review",
                "mga-review",
                "insurer-review",
                "reinsurer-review",
                "portfolio-analysis",
                "consortium-preview",
            },
            created_at=utc_now(),
        )
        self.write_public_json("config/underwriting-config.json", config.to_public_dict())
        return self.status()

    def status(self) -> UnderwritingStatus:
        """Return source-free workspace status."""

        present = tuple(
            directory
            for directory in UNDERWRITING_DIRECTORIES
            if self.safe_child(directory).is_dir()
        )
        missing = tuple(
            directory for directory in UNDERWRITING_DIRECTORIES if directory not in present
        )
        config = self._read_config()
        privacy = check_underwriting_public_artifact_tree(self.root) if self.root.exists() else None
        reason_codes: list[str] = []
        if self.root.is_dir():
            reason_codes.append("UNDERWRITING_INITIALIZED")
        if (self.root / "private" / ".gitignore").is_file():
            reason_codes.append("UNDERWRITING_PRIVATE_WORKSPACE_GITIGNORED")
        if privacy is not None and privacy.status == "passed":
            reason_codes.append("UNDERWRITING_PUBLIC_PRIVACY_CHECK_PASSED")
        elif privacy is not None:
            reason_codes.append("UNDERWRITING_PUBLIC_PRIVACY_VIOLATION")
        return UnderwritingStatus(
            initialized=self.root.is_dir(),
            root=".codetrials/underwriting",
            profile=config.profile if config is not None else "uninitialized",
            directories_present=present,
            directories_missing=missing,
            private_gitignore_present=(self.root / "private" / ".gitignore").is_file(),
            privacy_status=privacy.status if privacy is not None else "not_initialized",
            production_enabled=False,
            reason_codes=tuple(reason_codes),
        )

    def doctor(self) -> list[dict[str, object]]:
        """Return public lifecycle checks without reading private contents."""

        status = self.status()
        checks: list[dict[str, object]] = [
            {
                "name": "workspace initialized",
                "status": "ok" if status.initialized else "fail",
                "detail": "managed underwriting root exists" if status.initialized else "run init",
            },
            {
                "name": "all managed directories",
                "status": "ok" if not status.directories_missing else "fail",
                "detail": (
                    "all directories present"
                    if not status.directories_missing
                    else ", ".join(status.directories_missing)
                ),
            },
            {
                "name": "private workspace gitignored",
                "status": "ok" if status.private_gitignore_present else "fail",
                "detail": "private/.gitignore present",
            },
            {
                "name": "public privacy check",
                "status": "ok" if status.privacy_status == "passed" else "fail",
                "detail": status.privacy_status,
            },
            {
                "name": "production disabled by default",
                "status": "ok" if not status.production_enabled else "fail",
                "detail": "fixture-first local product mode",
            },
        ]
        assert_underwriting_public_artifact(checks, source="underwriting-doctor.json")
        return checks

    def clean(self, *, confirm: bool = False, dry_run: bool = False) -> dict[str, object]:
        """Clean managed private/latest material with explicit confirmation."""

        targets = ("private", "latest")
        if dry_run or not confirm:
            payload: dict[str, object] = {
                "schema_version": "4.7",
                "decision": "dry_run" if dry_run else "skipped",
                "targets": list(targets),
                "reason_codes": ["UNDERWRITING_CLEAN_SKIPPED_CONFIRMATION_REQUIRED"],
                "privacy": "underwriting clean requires explicit confirmation",
            }
            assert_underwriting_public_artifact(payload, source="underwriting-clean.json")
            return payload
        removed: list[str] = []
        for relative in targets:
            path = self.safe_child(relative)
            if path.exists():
                if path.is_symlink():
                    raise ValueError("managed underwriting path is a symlink")
                shutil.rmtree(path)
                removed.append(relative)
                path.mkdir(parents=True, exist_ok=True)
        self._write_private_gitignore()
        payload = {
            "schema_version": "4.7",
            "decision": "cleaned",
            "removed": removed,
            "reason_codes": ["UNDERWRITING_CLEAN_COMPLETED"],
            "privacy": "clean removed only managed underwriting private/latest directories",
        }
        assert_underwriting_public_artifact(payload, source="underwriting-clean.json")
        return payload

    def retention_preview(self) -> dict[str, object]:
        """Return the public retention policy without deleting anything."""

        config = self._read_config()
        payload: dict[str, object] = {
            "schema_version": "4.7",
            "retention_days": config.retention_days if config is not None else 365,
            "decision": "preview_only",
            "managed_workspace": ".codetrials/underwriting",
            "reason_codes": ["UNDERWRITING_TECHNICAL_FACTS_ONLY"],
            "privacy": "source-free underwriting retention preview",
        }
        assert_underwriting_public_artifact(payload, source="underwriting-retention.json")
        return payload

    def delete_participant(
        self,
        participant_id: str,
        *,
        confirm: bool = False,
    ) -> dict[str, object]:
        """Delete managed artifacts matching an anonymous participant ID."""

        if not _PARTICIPANT_ID.fullmatch(participant_id):
            raise ValueError("participant_id must be a compact anonymous participant-* identifier")
        if not confirm:
            payload: dict[str, object] = {
                "schema_version": "4.7",
                "decision": "skipped",
                "participant_id": participant_id,
                "reason_codes": ["UNDERWRITING_CLEAN_SKIPPED_CONFIRMATION_REQUIRED"],
                "privacy": "participant deletion requires explicit confirmation",
            }
            assert_underwriting_public_artifact(payload, source="underwriting-delete.json")
            return payload
        removed: list[str] = []
        root = self.root.resolve(strict=False)
        for path in sorted(self.root.rglob("*"), key=lambda item: len(item.parts), reverse=True):
            if path.is_symlink():
                raise ValueError("managed underwriting path is a symlink")
            resolved = path.resolve(strict=False)
            if not resolved.is_relative_to(root):
                raise ValueError("underwriting path escapes managed workspace")
            if participant_id not in path.name:
                continue
            relative = resolved.relative_to(root).as_posix()
            if path.is_dir():
                shutil.rmtree(path)
            elif path.exists():
                path.unlink()
            removed.append(relative)
        self._write_private_gitignore()
        payload = {
            "schema_version": "4.7",
            "decision": "deleted",
            "participant_id": participant_id,
            "removed": removed,
            "reason_codes": ["UNDERWRITING_CLEAN_COMPLETED"],
            "privacy": (
                "deleted only managed underwriting artifacts for an anonymous participant ID"
            ),
        }
        assert_underwriting_public_artifact(payload, source="underwriting-delete.json")
        return payload

    def write_public_json(self, relative: str, payload: object) -> Path:
        """Atomically write a source-free JSON artifact."""

        assert_underwriting_public_artifact(payload, source=relative)
        path = self.safe_child(relative)
        path.parent.mkdir(parents=True, exist_ok=True)
        data = json.dumps(payload, indent=2, sort_keys=True, default=str) + "\n"
        with tempfile.NamedTemporaryFile(
            "w",
            encoding="utf-8",
            dir=path.parent,
            prefix=f".{path.name}.",
            delete=False,
        ) as handle:
            handle.write(data)
            temp_path = Path(handle.name)
        temp_path.replace(path)
        return path

    def safe_child(self, relative: str | Path) -> Path:
        """Resolve a managed child path and reject traversal or symlink escapes."""

        raw = Path(relative)
        if raw.is_absolute():
            raise ValueError("underwriting path must be relative")
        current = self.root
        for part in raw.parts:
            current = current / part
            if current.exists() and current.is_symlink():
                raise ValueError("underwriting path includes a symlink")
        path = (self.root / raw).resolve(strict=False)
        root = self.root.resolve(strict=False)
        if not path.is_relative_to(root):
            raise ValueError("underwriting path escapes managed workspace")
        return path

    def _write_private_gitignore(self) -> None:
        private = self.safe_child("private")
        private.mkdir(parents=True, exist_ok=True)
        (private / ".gitignore").write_text("*\n!.gitignore\n", encoding="utf-8")

    def _read_config(self) -> UnderwritingConfig | None:
        path = self.root / "config" / "underwriting-config.json"
        if not path.is_file():
            return None
        raw: object = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            return None
        return UnderwritingConfig.model_validate(cast("dict[str, object]", raw))
