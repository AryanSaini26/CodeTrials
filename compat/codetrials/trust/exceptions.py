"""Trust evidence exception register (Phase 19).

Tracks accepted risks / evidence exceptions. Exceptions are stored as records and surface in reports
and Trust Center limitations. Expiring an exception is confirm-gated. Public-safe: categories and
reasons only (reasons are caller-provided and must not include private data).
"""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from codetrials.trust.common import find_forbidden_keys, make_id
from codetrials.trust.store import list_records, load_record, save_record

SCHEMA_VERSION = "1.0"


def create_exception(
    repo_root: Path, gap_id: str, reason: str, *, scope_bucket: str = "narrow"
) -> dict[str, object]:
    """Create an evidence exception (accepted risk) for a gap."""
    now = datetime.now(UTC).isoformat()
    exception: dict[str, object] = {
        "exception_id": make_id("cttrustexc", {"gap": gap_id, "at": now}),
        "schema_version": SCHEMA_VERSION,
        "kind": "trust_exception",
        "gap_id": gap_id,
        "reason": reason,
        "scope_bucket": scope_bucket,
        "status": "active",
        "created_at": now,
    }
    if find_forbidden_keys(exception):
        exception["reason"] = "[redacted]"
        exception["redaction_applied"] = True
    key = str(exception["exception_id"])
    save_record(repo_root, "exceptions", key, exception)
    return exception


def list_exceptions(repo_root: Path) -> list[dict[str, object]]:
    records = list_records(repo_root, "exceptions")
    return [cast("dict[str, object]", r) for r in records if isinstance(r, dict)]


def get_exception(repo_root: Path, exception_id: str) -> dict[str, object] | None:
    record = load_record(repo_root, "exceptions", exception_id)
    return cast("dict[str, object]", record) if isinstance(record, dict) else None


def expire_exception(
    repo_root: Path, exception_id: str, *, confirm: bool
) -> dict[str, object] | None:
    exception = get_exception(repo_root, exception_id)
    if exception is None:
        return None
    if not confirm:
        return {"exception_id": exception_id, "status": exception.get("status"),
                "would_expire": True}
    exception["status"] = "expired"
    exception["expired_at"] = datetime.now(UTC).isoformat()
    save_record(repo_root, "exceptions", exception_id, exception)
    return exception


def active_exceptions(repo_root: Path) -> list[dict[str, object]]:
    return [e for e in list_exceptions(repo_root) if e.get("status") == "active"]
