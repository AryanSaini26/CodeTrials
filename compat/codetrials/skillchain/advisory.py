"""Advisory and revocation system (Phase 20).

Creates advisories for vulnerable/stale package versions and revokes unsafe versions. Advisories and
revocations affect install/update decisions: a revoked version blocks; an active advisory requires
approval. Confirm-gated revocation. Public-safe: statuses, reason codes, version ranges, and hashes.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from codetrials.skillchain.common import make_id
from codetrials.skillchain.reasons import ADVISORY_ACTIONS

_REASON_FOR: dict[str, str] = {
    "unsafe-permission": "SKILLCHAIN_UNSAFE_PERMISSION",
    "secret": "SKILLCHAIN_SECRET_PATTERN_DETECTED",
    "dangerous-command": "SKILLCHAIN_DANGEROUS_COMMAND",
    "mcp-tool-risk": "SKILLCHAIN_MCP_TOOL_RISK",
    "incompatible": "SKILLCHAIN_INCOMPATIBLE_REPO",
    "signature-invalid": "SKILLCHAIN_SIGNATURE_INVALID",
    "stale": "SKILLCHAIN_ADVISORY_ACTIVE",
}

_SEVERITY_FOR: dict[str, str] = {
    "unsafe-permission": "high",
    "secret": "critical",
    "dangerous-command": "critical",
    "mcp-tool-risk": "high",
    "incompatible": "medium",
    "signature-invalid": "critical",
    "stale": "low",
}


class AdvisoryError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class Advisory:
    advisory_id: str
    package_name: str
    version_range: str
    severity: str
    reason_codes: tuple[str, ...]
    recommended_action: str
    status: str
    evidence_hashes: tuple[str, ...]
    created_at: str

    def to_dict(self) -> dict[str, object]:
        return {
            "advisory_id": self.advisory_id,
            "package_name": self.package_name,
            "version_range": self.version_range,
            "severity": self.severity,
            "reason_codes": list(self.reason_codes),
            "recommended_action": self.recommended_action,
            "status": self.status,
            "evidence_hashes": list(self.evidence_hashes),
            "created_at": self.created_at,
        }


def create_advisory(
    *, package: str, reason: str, version_range: str = ">=0.0.0",
    recommended_action: str = "approval_required", evidence_hashes: tuple[str, ...] = (),
) -> Advisory:
    reason_code = _REASON_FOR.get(reason, "SKILLCHAIN_ADVISORY_ACTIVE")
    action = recommended_action if recommended_action in ADVISORY_ACTIONS else "approval_required"
    return Advisory(
        advisory_id=make_id("ctadv", [package, reason, version_range]),
        package_name=package,
        version_range=version_range,
        severity=_SEVERITY_FOR.get(reason, "medium"),
        reason_codes=(reason_code, "SKILLCHAIN_ADVISORY_ACTIVE"),
        recommended_action=action,
        status="package_advisory_active",
        evidence_hashes=evidence_hashes,
        created_at=datetime.now(UTC).isoformat(),
    )


def advisory_from_dict(raw: dict[str, object]) -> Advisory:
    return Advisory(
        advisory_id=str(raw.get("advisory_id", "")),
        package_name=str(raw.get("package_name", "")),
        version_range=str(raw.get("version_range", ">=0.0.0")),
        severity=str(raw.get("severity", "medium")),
        reason_codes=tuple(str(x) for x in cast("list[object]", raw.get("reason_codes", []))),
        recommended_action=str(raw.get("recommended_action", "approval_required")),
        status=str(raw.get("status", "package_advisory_active")),
        evidence_hashes=tuple(
            str(x) for x in cast("list[object]", raw.get("evidence_hashes", []))),
        created_at=str(raw.get("created_at", "")),
    )


@dataclass(frozen=True, slots=True)
class Revocation:
    revocation_id: str
    package_name: str
    version: str
    reason_codes: tuple[str, ...]
    status: str
    created_at: str

    def to_dict(self) -> dict[str, object]:
        return {
            "revocation_id": self.revocation_id,
            "package_name": self.package_name,
            "version": self.version,
            "reason_codes": list(self.reason_codes),
            "status": self.status,
            "created_at": self.created_at,
        }


def revoke_version(
    *, package: str, version: str, reason: str, confirm: bool = False,
) -> Revocation:
    if not confirm:
        raise AdvisoryError("revocation requires --confirm")
    reason_code = _REASON_FOR.get(reason, "SKILLCHAIN_REVOKED_VERSION")
    return Revocation(
        revocation_id=make_id("ctrev", [package, version, reason]),
        package_name=package, version=version,
        reason_codes=(reason_code, "SKILLCHAIN_REVOKED_VERSION"),
        status="package_revoked", created_at=datetime.now(UTC).isoformat())


def revocation_from_dict(raw: dict[str, object]) -> Revocation:
    return Revocation(
        revocation_id=str(raw.get("revocation_id", "")),
        package_name=str(raw.get("package_name", "")),
        version=str(raw.get("version", "")),
        reason_codes=tuple(str(x) for x in cast("list[object]", raw.get("reason_codes", []))),
        status=str(raw.get("status", "package_revoked")),
        created_at=str(raw.get("created_at", "")),
    )


def save_advisory(repo_root: Path, advisory: Advisory) -> Path:
    from codetrials.skillchain.store import save_record

    return save_record(repo_root, "advisories", advisory.advisory_id, advisory.to_dict())


def list_advisories(repo_root: Path) -> list[Advisory]:
    from codetrials.skillchain.store import list_records

    return [advisory_from_dict(cast("dict[str, object]", r))
            for r in list_records(repo_root, "advisories") if isinstance(r, dict)]


def save_revocation(repo_root: Path, revocation: Revocation) -> Path:
    from codetrials.skillchain.store import save_record

    return save_record(repo_root, "revocations", revocation.revocation_id, revocation.to_dict())


def list_revocations(repo_root: Path) -> list[Revocation]:
    from codetrials.skillchain.store import list_records

    return [revocation_from_dict(cast("dict[str, object]", r))
            for r in list_records(repo_root, "revocations") if isinstance(r, dict)]


def is_revoked(repo_root: Path, name: str, version: str) -> bool:
    return any(r.package_name == name and r.version == version
               for r in list_revocations(repo_root))


def active_advisory(repo_root: Path, name: str) -> Advisory | None:
    for advisory in list_advisories(repo_root):
        if advisory.package_name == name and advisory.status == "package_advisory_active":
            return advisory
    return None
