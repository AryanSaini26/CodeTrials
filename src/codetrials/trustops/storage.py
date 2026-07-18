"""Managed local storage for TrustOps v4.5."""

from __future__ import annotations

import json
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, cast

from pydantic import BaseModel, ConfigDict

from codetrials.trustops.models import SCHEMA_VERSION, TrustOpsProfile, utc_now
from codetrials.trustops.privacy import assert_trustops_public_artifact, check_public_artifact_tree

TRUSTOPS_DIRECTORIES: tuple[str, ...] = (
    "config",
    "private",
    "frameworks",
    "reviews",
    "questions",
    "requirements",
    "evidence",
    "answers",
    "records",
    "trust-center",
    "buyer-rooms",
    "changes",
    "exports",
    "reports",
    "metrics",
    "demo",
    "latest",
)

TRUSTOPS_PROFILES: tuple[TrustOpsProfile, ...] = (
    "fixture",
    "local-private",
    "buyer-review",
    "partner-review",
    "public-sample",
)


class TrustOpsConfig(BaseModel):
    """Strict local TrustOps workspace config."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["4.5"] = SCHEMA_VERSION
    profile: TrustOpsProfile = "fixture"
    production_enabled: Literal[False] = False
    private_input_enabled: bool = False
    public_exports_enabled: bool = False
    created_at: str
    privacy: str = "TrustOps private inputs stay local; production is disabled by default"

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_trustops_public_artifact(payload, source="trustops-config.json")
        return payload


@dataclass(frozen=True, slots=True)
class TrustOpsStatus:
    """Public local workspace status."""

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
            "schema_version": "4.5",
            "initialized": self.initialized,
            "workspace_root": self.root,
            "profile": self.profile,
            "directories_present": list(self.directories_present),
            "directories_missing": list(self.directories_missing),
            "private_gitignore_present": self.private_gitignore_present,
            "privacy_status": self.privacy_status,
            "reason_codes": list(self.reason_codes),
            "privacy": "source-free TrustOps workspace status",
        }
        assert_trustops_public_artifact(payload, source="trustops-status.json")
        return payload


class TrustOpsWorkspace:
    """Path-contained TrustOps workspace under a repository root."""

    def __init__(self, repo_root: Path) -> None:
        self.repo_root = repo_root.resolve(strict=False)
        self.root = self.repo_root / ".codetrials" / "trustops"

    def init(self, *, profile: TrustOpsProfile = "fixture") -> TrustOpsStatus:
        """Create the managed TrustOps layout idempotently."""

        if profile not in TRUSTOPS_PROFILES:
            raise ValueError(f"unsupported TrustOps profile: {profile}")
        for directory in TRUSTOPS_DIRECTORIES:
            self.safe_child(directory).mkdir(parents=True, exist_ok=True)
        self._write_private_gitignore()
        config = TrustOpsConfig(
            profile=profile,
            private_input_enabled=profile in {"local-private", "buyer-review", "partner-review"},
            public_exports_enabled=profile == "public-sample",
            created_at=utc_now(),
        )
        self.write_public_json("config/trustops-config.json", config.to_public_dict())
        return self.status()

    def status(self) -> TrustOpsStatus:
        """Return a source-free workspace status."""

        present = tuple(
            directory for directory in TRUSTOPS_DIRECTORIES if self.safe_child(directory).is_dir()
        )
        missing = tuple(directory for directory in TRUSTOPS_DIRECTORIES if directory not in present)
        config = self._read_config()
        privacy = check_public_artifact_tree(self.root) if self.root.exists() else None
        reason_codes: list[str] = []
        if self.root.is_dir():
            reason_codes.append("TRUSTOPS_INITIALIZED")
        if (self.root / "private" / ".gitignore").is_file():
            reason_codes.append("TRUSTOPS_PRIVATE_WORKSPACE_GITIGNORED")
        if privacy is not None and privacy.status == "passed":
            reason_codes.append("TRUSTOPS_PUBLIC_PRIVACY_CHECK_PASSED")
        elif privacy is not None:
            reason_codes.append("TRUSTOPS_PUBLIC_PRIVACY_VIOLATION")
        return TrustOpsStatus(
            initialized=self.root.is_dir(),
            root=".codetrials/trustops",
            profile=config.profile if config is not None else "uninitialized",
            directories_present=present,
            directories_missing=missing,
            private_gitignore_present=(self.root / "private" / ".gitignore").is_file(),
            privacy_status=privacy.status if privacy is not None else "not_initialized",
            reason_codes=tuple(reason_codes),
        )

    def doctor(self) -> list[dict[str, object]]:
        """Return public lifecycle checks for the managed workspace."""

        status = self.status()
        checks: list[dict[str, object]] = [
            {
                "name": "workspace initialized",
                "status": "ok" if status.initialized else "fail",
                "detail": "managed TrustOps root exists" if status.initialized else "run init",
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
        assert_trustops_public_artifact(checks, source="trustops-doctor.json")
        return checks

    def clean(self, *, confirm: bool = False) -> dict[str, object]:
        """Delete only managed private/review temp material after explicit confirmation."""

        if not confirm:
            return {
                "schema_version": "4.5",
                "decision": "skipped",
                "reason_codes": ["TRUSTOPS_CLEAN_SKIPPED_CONFIRMATION_REQUIRED"],
                "privacy": "clean requires explicit confirmation and never deletes unrelated paths",
            }
        removed: list[str] = []
        for relative in ("private", "exports"):
            path = self.safe_child(relative)
            if path.exists():
                if path.is_symlink():
                    raise ValueError("managed TrustOps path is a symlink")
                shutil.rmtree(path)
                removed.append(relative)
                path.mkdir(parents=True, exist_ok=True)
        self._write_private_gitignore()
        payload: dict[str, object] = {
            "schema_version": "4.5",
            "decision": "cleaned",
            "removed": removed,
            "reason_codes": ["TRUSTOPS_CLEAN_COMPLETED"],
            "privacy": "clean removed only managed TrustOps private/export directories",
        }
        assert_trustops_public_artifact(payload, source="trustops-clean.json")
        return payload

    def write_public_json(self, relative: str, payload: object) -> Path:
        """Atomically write a source-free JSON artifact below the managed workspace."""

        assert_trustops_public_artifact(payload, source=relative)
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
        """Resolve a child path and reject traversal/symlink escapes."""

        raw = Path(relative)
        if raw.is_absolute():
            raise ValueError("TrustOps path must be relative")
        current = self.root
        for part in raw.parts:
            current = current / part
            if current.exists() and current.is_symlink():
                raise ValueError("TrustOps path includes a symlink")
        path = (self.root / raw).resolve(strict=False)
        root = self.root.resolve(strict=False)
        if not path.is_relative_to(root):
            raise ValueError("TrustOps path escapes managed workspace")
        existing = path
        while not existing.exists() and existing != root:
            existing = existing.parent
        if existing.exists() and existing.is_symlink():
            raise ValueError("TrustOps path includes a symlink")
        return path

    def _write_private_gitignore(self) -> None:
        private = self.safe_child("private")
        private.mkdir(parents=True, exist_ok=True)
        (private / ".gitignore").write_text("*\n!.gitignore\n", encoding="utf-8")

    def _read_config(self) -> TrustOpsConfig | None:
        path = self.root / "config" / "trustops-config.json"
        if not path.is_file():
            return None
        raw: object = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            return None
        return TrustOpsConfig.model_validate(cast("dict[str, object]", raw))
