"""Local registry records for CodeTrials verification artifacts."""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from codetrials.badge import build_badge
from codetrials.db import RunRepository

RegistryStatus = Literal["verified", "blocked", "approval_required"]
RegistryVisibility = Literal["private", "public"]


@dataclass(frozen=True, slots=True)
class RegistryRecord:
    package_id: str
    visibility: RegistryVisibility
    status: RegistryStatus
    agent_category: str
    task_category: str
    created_at: str
    acv_package_hash: str
    public_report_url: str | None


def build_registry_record(
    history: RunRepository,
    suite_run_id: str,
    *,
    visibility: RegistryVisibility = "private",
    public_report_url: str | None = None,
) -> RegistryRecord:
    """Build a local registry record from a suite run."""
    suite = history.get_suite_run(suite_run_id)
    if suite is None:
        raise ValueError(f"unknown suite run: {suite_run_id}")
    badge = build_badge(history, suite.id)
    package_hash = _hash_json(
        {
            "suite_run_id": suite.id,
            "status": suite.status,
            "score": suite.average_score,
            "badge_token": badge.token,
        }
    )
    return RegistryRecord(
        package_id=f"acv-{suite.id}",
        visibility=visibility,
        status=_status(suite.status),
        agent_category="suite",
        task_category="mixed",
        created_at=_utc_now(),
        acv_package_hash=package_hash,
        public_report_url=public_report_url,
    )


def registry_record_json(record: RegistryRecord) -> str:
    """Render a stable registry record payload."""
    return json.dumps(asdict(record), indent=2, sort_keys=True) + "\n"


def publish_registry_record(
    repo_root: Path,
    record: RegistryRecord,
    *,
    dry_run: bool = True,
) -> Path | None:
    """Persist a local registry record unless this is a dry-run."""
    if record.visibility == "public" and not record.public_report_url:
        raise ValueError("public registry records require a public_report_url")
    if dry_run:
        return None
    root = repo_root / ".codetrials" / "registry"
    root.mkdir(parents=True, exist_ok=True)
    path = root / f"{record.package_id}.json"
    path.write_text(registry_record_json(record), encoding="utf-8")
    return path


def load_registry_record(repo_root: Path, package_id: str) -> RegistryRecord | None:
    """Load a local registry record by package ID."""
    path = repo_root / ".codetrials" / "registry" / f"{package_id}.json"
    if not path.is_file():
        return None
    raw = json.loads(path.read_text(encoding="utf-8"))
    return RegistryRecord(**raw)


def verify_registry_record(record: RegistryRecord) -> bool:
    """Lightweight offline validation for a registry record."""
    if not record.package_id.startswith("acv-"):
        return False
    if len(record.acv_package_hash) != 64:
        return False
    if record.visibility == "public" and not record.public_report_url:
        return False
    return record.status in {"verified", "blocked", "approval_required"}


def _status(status: str) -> RegistryStatus:
    if status == "passed":
        return "verified"
    if status == "blocked":
        return "blocked"
    return "approval_required"


def _hash_json(value: object) -> str:
    data = json.dumps(value, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def _utc_now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")
