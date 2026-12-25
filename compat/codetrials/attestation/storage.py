"""Contained, atomic local storage for v4.8 attestation artifacts."""

from __future__ import annotations

import json
import shutil
import tempfile
from pathlib import Path

from pydantic import BaseModel, ConfigDict

from codetrials.attestation.models import AttestationProfile, utc_now
from codetrials.attestation.privacy import assert_public_artifact, check_public_tree

DIRECTORIES = (
    "config", "private", "manifests", "provenance", "references", "endorsements",
    "evidence", "results", "identities", "secrets", "receipts", "monitoring", "providers",
    "conformance", "reports", "demo", "latest",
)
PROFILES: tuple[str, ...] = (
    "fixture", "software-emulated", "local-tpm", "aws-nitro", "gcp-confidential",
    "azure-confidential", "spiffe-workload", "nvidia-gpu", "composite",
    "production-disabled-by-default",
)


class AttestationConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: str = "4.8"
    profile: AttestationProfile = "fixture"
    live_provider_calls: bool = False
    external_secret_release: bool = False
    hardware_backed_claim_allowed: bool = False
    created_at: str


class AttestationWorkspace:
    def __init__(self, repo_root: Path) -> None:
        self.repo_root = repo_root.resolve()
        self.root = self.repo_root / ".codetrials" / "attestation"

    def init(self, profile: AttestationProfile = "fixture") -> dict[str, object]:
        if profile not in PROFILES:
            raise ValueError(f"unsupported attestation profile: {profile}")
        for directory in DIRECTORIES:
            self.safe_child(directory).mkdir(parents=True, exist_ok=True)
        self._private_gitignore()
        config = AttestationConfig(profile=profile, created_at=utc_now())
        self.write_public_json("config/attestation.json", config.model_dump(mode="json"))
        return self.status()

    def status(self) -> dict[str, object]:
        present = [name for name in DIRECTORIES if self.safe_child(name).is_dir()]
        privacy = check_public_tree(self.root) if self.root.exists() else None
        return {
            "schema_version": "4.8", "initialized": self.root.is_dir(),
            "workspace_root": ".codetrials/attestation", "directories_present": present,
            "directories_missing": [name for name in DIRECTORIES if name not in present],
            "private_gitignore_present": self.safe_child("private/.gitignore").is_file(),
            "privacy_status": privacy.status if privacy else "not_initialized",
            "live_provider_calls": False, "external_secret_release": False,
            "reason_codes": ["ATTESTATION_INITIALIZED"] if self.root.is_dir() else [],
        }

    def doctor(self) -> list[dict[str, object]]:
        status = self.status()
        return [
            {"name": "workspace", "status": "ok" if status["initialized"] else "fail"},
            {
                "name": "managed directories",
                "status": "ok" if not status["directories_missing"] else "fail",
            },
            {
                "name": "private gitignore",
                "status": "ok" if status["private_gitignore_present"] else "fail",
            },
            {
                "name": "public privacy",
                "status": "ok" if status["privacy_status"] == "passed" else "fail",
            },
            {"name": "live providers disabled", "status": "ok"},
            {"name": "external secret release disabled", "status": "ok"},
        ]

    def clean(self, *, dry_run: bool = False, confirm: bool = False) -> dict[str, object]:
        targets = ("private", "latest")
        if dry_run or not confirm:
            return {
                "schema_version": "4.8",
                "decision": "dry_run" if dry_run else "skipped",
                "targets": list(targets),
                "reason_codes": ["ATTESTATION_CLEAN_CONFIRMATION_REQUIRED"],
            }
        for target in targets:
            path = self.safe_child(target)
            if path.is_symlink():
                raise ValueError("managed attestation path is a symlink")
            if path.exists():
                shutil.rmtree(path)
            path.mkdir(parents=True)
        self._private_gitignore()
        return {
            "schema_version": "4.8",
            "decision": "cleaned",
            "targets": list(targets),
            "reason_codes": ["ATTESTATION_CLEAN_COMPLETED"],
        }

    def safe_child(self, relative: str | Path) -> Path:
        raw = Path(relative)
        if raw.is_absolute():
            raise ValueError("attestation path must be relative")
        current = self.root
        for part in raw.parts:
            current /= part
            if current.exists() and current.is_symlink():
                raise ValueError("attestation path includes a symlink")
        path = (self.root / raw).resolve(strict=False)
        if not path.is_relative_to(self.root.resolve(strict=False)):
            raise ValueError("attestation path escapes managed workspace")
        return path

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

    def _private_gitignore(self) -> None:
        private = self.safe_child("private")
        private.mkdir(parents=True, exist_ok=True)
        (private / ".gitignore").write_text("*\n!.gitignore\n", encoding="utf-8")
