"""Contained and atomic local storage for v4.9 transaction artifacts."""

from __future__ import annotations

import json
import shutil
import tempfile
from pathlib import Path

from codetrials.transactions.config import PROFILES, TransactionConfig, build_config
from codetrials.transactions.models import TransactionProfile
from codetrials.transactions.privacy import assert_public_artifact, check_public_tree

DIRECTORIES = (
    "config",
    "private",
    "intents",
    "plans",
    "participants",
    "preconditions",
    "reservations",
    "journal",
    "snapshots",
    "idempotency",
    "inbox",
    "outbox",
    "approvals",
    "permits",
    "receipts",
    "reconciliation",
    "recovery",
    "telemetry",
    "conformance",
    "reports",
    "demo",
    "latest",
)


class TransactionWorkspace:
    def __init__(self, repo_root: Path) -> None:
        self.repo_root = repo_root.resolve()
        self.root = self.repo_root / ".codetrials" / "transactions"

    def init(self, profile: TransactionProfile = "fixture") -> dict[str, object]:
        if profile not in PROFILES:
            raise ValueError(f"unsupported transaction profile: {profile}")
        for directory in DIRECTORIES:
            self.safe_child(directory).mkdir(parents=True, exist_ok=True)
        self._private_gitignore()
        config = build_config(profile)
        self.write_public_json("config/transactions.json", config.model_dump(mode="json"))
        return self.status()

    def load_config(self) -> TransactionConfig:
        path = self.safe_child("config/transactions.json")
        if not path.is_file():
            raise ValueError("transaction workspace is not initialized")
        return TransactionConfig.model_validate_json(path.read_text(encoding="utf-8"))

    def status(self) -> dict[str, object]:
        present = [name for name in DIRECTORIES if self.safe_child(name).is_dir()]
        privacy = check_public_tree(self.root) if self.root.exists() else None
        return {
            "schema_version": "4.9",
            "initialized": self.root.is_dir(),
            "workspace_root": ".codetrials/transactions",
            "directories_present": present,
            "directories_missing": [name for name in DIRECTORIES if name not in present],
            "private_gitignore_present": self.safe_child("private/.gitignore").is_file(),
            "privacy_status": privacy.status if privacy else "not_initialized",
            "external_mutations_enabled": False,
            "live_participants_enabled": False,
            "reason_codes": ["TRANSACTION_WORKSPACE_INITIALIZED"] if self.root.is_dir() else [],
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
            {"name": "external mutations disabled", "status": "ok"},
            {"name": "live participants disabled", "status": "ok"},
            {"name": "irreversible fixture actions simulated", "status": "ok"},
        ]

    def clean(self, *, dry_run: bool = False, confirm: bool = False) -> dict[str, object]:
        targets = ("private", "latest")
        if dry_run or not confirm:
            return {
                "schema_version": "4.9",
                "decision": "dry_run" if dry_run else "skipped",
                "targets": list(targets),
                "reason_codes": ["TRANSACTION_CLEAN_CONFIRMATION_REQUIRED"],
            }
        for target in targets:
            path = self.safe_child(target)
            if path.is_symlink():
                raise ValueError("managed transaction path is a symlink")
            if path.exists():
                shutil.rmtree(path)
            path.mkdir(parents=True)
        self._private_gitignore()
        return {
            "schema_version": "4.9",
            "decision": "cleaned",
            "targets": list(targets),
            "reason_codes": ["TRANSACTION_CLEAN_COMPLETED"],
        }

    def safe_child(self, relative: str | Path) -> Path:
        raw = Path(relative)
        if raw.is_absolute():
            raise ValueError("transaction path must be relative")
        current = self.root
        for part in raw.parts:
            current /= part
            if current.exists() and current.is_symlink():
                raise ValueError("transaction path includes a symlink")
        path = (self.root / raw).resolve(strict=False)
        if not path.is_relative_to(self.root.resolve(strict=False)):
            raise ValueError("transaction path escapes managed workspace")
        return path

    def resolve_output(self, output: Path) -> Path:
        candidate = output.resolve(strict=False) if output.is_absolute() else (
            self.repo_root / output
        ).resolve(strict=False)
        if not candidate.is_relative_to(self.root.resolve(strict=False)):
            raise ValueError("output must be inside .codetrials/transactions")
        relative = candidate.relative_to(self.root.resolve(strict=False))
        return self.safe_child(relative)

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
