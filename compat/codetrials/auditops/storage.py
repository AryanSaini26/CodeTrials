"""Managed local storage for AuditOps v4.6."""

from __future__ import annotations

import json
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, cast

from pydantic import BaseModel, ConfigDict

from codetrials.auditops.models import SCHEMA_VERSION, AuditOpsProfile, utc_now
from codetrials.auditops.privacy import assert_auditops_public_artifact, check_public_artifact_tree

AUDITOPS_DIRECTORIES: tuple[str, ...] = (
    "config",
    "private",
    "engagements",
    "scopes",
    "frameworks",
    "plans",
    "runs",
    "environments",
    "evidence",
    "reviews",
    "findings",
    "exceptions",
    "remediation",
    "retests",
    "records",
    "cycles",
    "partner-workspaces",
    "buyer-packages",
    "exports",
    "reports",
    "demo",
    "latest",
)

AUDITOPS_PROFILES: tuple[AuditOpsProfile, ...] = (
    "fixture",
    "vendor-readiness",
    "independent-review",
    "partner-workspace",
    "enterprise-review",
    "public-sample",
)


class AuditOpsConfig(BaseModel):
    """Strict local AuditOps config."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["4.6"] = SCHEMA_VERSION
    profile: AuditOpsProfile = "fixture"
    production_enabled: Literal[False] = False
    private_material_enabled: bool = False
    created_at: str
    privacy: str = "AuditOps private material stays local; production is disabled by default"

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="auditops-config.json")
        return payload


@dataclass(frozen=True, slots=True)
class AuditOpsStatus:
    """Source-free local AuditOps workspace status."""

    initialized: bool
    root: str
    profile: str
    directories_present: tuple[str, ...]
    directories_missing: tuple[str, ...]
    private_gitignore_present: bool
    privacy_status: str
    reason_codes: tuple[str, ...]

    def to_public_dict(self) -> dict[str, object]:
        payload: dict[str, object] = {
            "schema_version": "4.6",
            "initialized": self.initialized,
            "workspace_root": self.root,
            "profile": self.profile,
            "directories_present": list(self.directories_present),
            "directories_missing": list(self.directories_missing),
            "private_gitignore_present": self.private_gitignore_present,
            "privacy_status": self.privacy_status,
            "reason_codes": list(self.reason_codes),
            "privacy": "source-free AuditOps workspace status",
        }
        assert_auditops_public_artifact(payload, source="auditops-status.json")
        return payload


class AuditOpsWorkspace:
    """Path-contained AuditOps workspace under a repository root."""

    def __init__(self, repo_root: Path) -> None:
        self.repo_root = repo_root.resolve(strict=False)
        self.root = self.repo_root / ".codetrials" / "auditops"

    def init(self, *, profile: AuditOpsProfile = "fixture") -> AuditOpsStatus:
        """Create the managed AuditOps layout idempotently."""

        if profile not in AUDITOPS_PROFILES:
            raise ValueError(f"unsupported AuditOps profile: {profile}")
        for directory in AUDITOPS_DIRECTORIES:
            self.safe_child(directory).mkdir(parents=True, exist_ok=True)
        self._write_private_gitignore()
        config = AuditOpsConfig(
            profile=profile,
            private_material_enabled=profile
            in {"vendor-readiness", "independent-review", "partner-workspace", "enterprise-review"},
            created_at=utc_now(),
        )
        self.write_public_json("config/auditops-config.json", config.to_public_dict())
        return self.status()

    def status(self) -> AuditOpsStatus:
        """Return source-free workspace status."""

        present = tuple(
            directory for directory in AUDITOPS_DIRECTORIES if self.safe_child(directory).is_dir()
        )
        missing = tuple(directory for directory in AUDITOPS_DIRECTORIES if directory not in present)
        config = self._read_config()
        privacy = check_public_artifact_tree(self.root) if self.root.exists() else None
        reason_codes: list[str] = []
        if self.root.is_dir():
            reason_codes.append("AUDITOPS_INITIALIZED")
        if (self.root / "private" / ".gitignore").is_file():
            reason_codes.append("AUDITOPS_PRIVATE_WORKSPACE_GITIGNORED")
        if privacy is not None and privacy.status == "passed":
            reason_codes.append("AUDITOPS_PUBLIC_PRIVACY_CHECK_PASSED")
        elif privacy is not None:
            reason_codes.append("AUDITOPS_PUBLIC_PRIVACY_VIOLATION")
        return AuditOpsStatus(
            initialized=self.root.is_dir(),
            root=".codetrials/auditops",
            profile=config.profile if config is not None else "uninitialized",
            directories_present=present,
            directories_missing=missing,
            private_gitignore_present=(self.root / "private" / ".gitignore").is_file(),
            privacy_status=privacy.status if privacy is not None else "not_initialized",
            reason_codes=tuple(reason_codes),
        )

    def doctor(self) -> list[dict[str, object]]:
        """Return public lifecycle checks."""

        status = self.status()
        checks: list[dict[str, object]] = [
            {
                "name": "workspace initialized",
                "status": "ok" if status.initialized else "fail",
                "detail": "managed AuditOps root exists" if status.initialized else "run init",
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
        ]
        assert_auditops_public_artifact(checks, source="auditops-doctor.json")
        return checks

    def clean(self, *, confirm: bool = False, dry_run: bool = False) -> dict[str, object]:
        """Clean managed private/export material with explicit confirmation."""

        targets = ("private", "exports")
        if dry_run or not confirm:
            payload: dict[str, object] = {
                "schema_version": "4.6",
                "decision": "dry_run" if dry_run else "skipped",
                "targets": list(targets),
                "reason_codes": ["AUDITOPS_CLEAN_SKIPPED_CONFIRMATION_REQUIRED"],
                "privacy": "AuditOps clean requires explicit confirmation",
            }
            assert_auditops_public_artifact(payload, source="auditops-clean.json")
            return payload
        removed: list[str] = []
        for relative in targets:
            path = self.safe_child(relative)
            if path.exists():
                if path.is_symlink():
                    raise ValueError("managed AuditOps path is a symlink")
                shutil.rmtree(path)
                removed.append(relative)
                path.mkdir(parents=True, exist_ok=True)
        self._write_private_gitignore()
        payload = {
            "schema_version": "4.6",
            "decision": "cleaned",
            "removed": removed,
            "reason_codes": ["AUDITOPS_CLEAN_COMPLETED"],
            "privacy": "clean removed only managed AuditOps private/export directories",
        }
        assert_auditops_public_artifact(payload, source="auditops-clean.json")
        return payload

    def write_public_json(self, relative: str, payload: object) -> Path:
        """Atomically write a source-free JSON artifact."""

        assert_auditops_public_artifact(payload, source=relative)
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

    def write_public_json_path(self, path: Path, payload: object) -> Path:
        """Write a source-free JSON artifact to a path contained in the AuditOps workspace."""

        target = path if path.is_absolute() else self.repo_root / path
        root = self.root.resolve(strict=False)
        resolved = target.resolve(strict=False)
        if not resolved.is_relative_to(root):
            raise ValueError("AuditOps output path must stay under .codetrials/auditops")
        return self.write_public_json(resolved.relative_to(root).as_posix(), payload)

    def safe_child(self, relative: str | Path) -> Path:
        """Resolve child path and reject traversal/symlink escapes."""

        raw = Path(relative)
        if raw.is_absolute():
            raise ValueError("AuditOps path must be relative")
        current = self.root
        for part in raw.parts:
            current = current / part
            if current.exists() and current.is_symlink():
                raise ValueError("AuditOps path includes a symlink")
        path = (self.root / raw).resolve(strict=False)
        root = self.root.resolve(strict=False)
        if not path.is_relative_to(root):
            raise ValueError("AuditOps path escapes managed workspace")
        return path

    def _write_private_gitignore(self) -> None:
        private = self.safe_child("private")
        private.mkdir(parents=True, exist_ok=True)
        (private / ".gitignore").write_text("*\n!.gitignore\n", encoding="utf-8")

    def _read_config(self) -> AuditOpsConfig | None:
        path = self.root / "config" / "auditops-config.json"
        if not path.is_file():
            return None
        raw: object = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            return None
        return AuditOpsConfig.model_validate(cast("dict[str, object]", raw))
