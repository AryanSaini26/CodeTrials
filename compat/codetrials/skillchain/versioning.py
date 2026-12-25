"""Versioning and updates (Phase 19).

Lists package versions, checks for available updates, and plans compatible/breaking updates. A
compatible update is auto-identifiable; a breaking (major) update requires approval; a revoked
target version blocks. Public-safe: version strings, update-status buckets, and reason codes.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import cast


def _parse(version: str) -> tuple[int, int, int]:
    parts = ([*version.split("."), "0", "0", "0"])[:3]
    try:
        return (int(parts[0]), int(parts[1]), int(parts[2]))
    except ValueError:
        return (0, 0, 0)


def _sort_key(version: str) -> tuple[int, int, int]:
    return _parse(version)


def update_kind(current: str, candidate: str) -> str:
    cur, cand = _parse(current), _parse(candidate)
    if cand <= cur:
        return "none"
    if cand[0] > cur[0]:
        return "major"
    if cand[1] > cur[1]:
        return "minor"
    return "patch"


@dataclass(frozen=True, slots=True)
class UpdateCheck:
    package_name: str
    current_version: str
    latest_version: str
    update_kind: str
    update_status: str  # up_to_date | package_update_available
    reason_codes: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "package_name": self.package_name,
            "current_version": self.current_version,
            "latest_version": self.latest_version,
            "update_kind": self.update_kind,
            "update_status": self.update_status,
            "reason_codes": list(self.reason_codes),
        }


def list_versions(registry: Path, name: str) -> list[str]:
    from codetrials.skillchain.registry import registry_versions

    return sorted(registry_versions(registry, name), key=_sort_key)


def check_update(registry: Path, name: str, current_version: str) -> UpdateCheck:
    versions = list_versions(registry, name)
    latest = versions[-1] if versions else current_version
    kind = update_kind(current_version, latest)
    status = "package_update_available" if kind != "none" else "up_to_date"
    reason_codes = ("SKILLCHAIN_UPDATE_AVAILABLE",) if kind != "none" else ()
    return UpdateCheck(
        package_name=name, current_version=current_version, latest_version=latest,
        update_kind=kind, update_status=status, reason_codes=reason_codes)


@dataclass(frozen=True, slots=True)
class UpdatePlan:
    package_name: str
    from_version: str
    to_version: str
    update_kind: str
    decision: str  # package_install_allowed | ..._requires_approval | ..._blocked
    reason_codes: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "package_name": self.package_name,
            "from_version": self.from_version,
            "to_version": self.to_version,
            "update_kind": self.update_kind,
            "decision": self.decision,
            "reason_codes": list(self.reason_codes),
        }


def plan_update(
    registry: Path, name: str, current_version: str, *, registry_root: Path | None = None,
) -> UpdatePlan:
    check = check_update(registry, name, current_version)
    target = check.latest_version
    kind = check.update_kind
    reason_codes: list[str] = []
    if kind == "none":
        decision = "package_install_allowed"
    elif kind == "major":
        decision = "package_install_requires_approval"
        reason_codes.append("SKILLCHAIN_UPDATE_AVAILABLE")
    else:
        decision = "package_install_allowed"
        reason_codes.append("SKILLCHAIN_UPDATE_AVAILABLE")

    if registry_root is not None:
        from codetrials.skillchain.advisory import is_revoked

        if is_revoked(registry_root, name, target):
            decision = "package_install_blocked"
            reason_codes.append("SKILLCHAIN_REVOKED_VERSION")
    return UpdatePlan(
        package_name=name, from_version=current_version, to_version=target,
        update_kind=kind, decision=decision, reason_codes=tuple(dict.fromkeys(reason_codes)))


def update_check_from_dict(raw: dict[str, object]) -> UpdateCheck:
    return UpdateCheck(
        package_name=str(raw.get("package_name", "")),
        current_version=str(raw.get("current_version", "")),
        latest_version=str(raw.get("latest_version", "")),
        update_kind=str(raw.get("update_kind", "none")),
        update_status=str(raw.get("update_status", "up_to_date")),
        reason_codes=tuple(str(x) for x in cast("list[object]", raw.get("reason_codes", []))))


def explain_update(plan: UpdatePlan) -> str:
    return (
        f"Update {plan.package_name} {plan.from_version} -> {plan.to_version} "
        f"({plan.update_kind}): {plan.decision}."
    )
