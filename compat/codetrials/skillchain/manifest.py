"""Package manifest model (Phase 3).

A stable, public-safe manifest for agent skills and WorkGraph playbooks. Carries categories,
buckets, and hashes only — never source, prompts, paths, names, or secrets. Local detail is
referenced by opaque hashes (``source_hash``, ``description_hash``).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import cast

from codetrials.skillchain.common import make_id
from codetrials.skillchain.reasons import PACKAGE_TYPES, PERMISSION_CATEGORIES, SOURCE_KINDS

SCHEMA_VERSION = "1.0"
_SEMVER = re.compile(r"^\d+\.\d+\.\d+$")
_NAME = re.compile(r"^[a-z0-9][a-z0-9-]{1,63}$")


def _empty_provenance() -> dict[str, object]:
    return {}


@dataclass(frozen=True, slots=True)
class PackageManifest:
    package_id: str
    schema_version: str
    name: str
    version: str
    package_type: str
    source_kind: str
    source_hash: str
    description_hash: str
    capability_categories: tuple[str, ...]
    permission_categories: tuple[str, ...]
    required_guardrails: tuple[str, ...]
    supported_agents: tuple[str, ...]
    supported_task_categories: tuple[str, ...]
    provenance: dict[str, object] = field(default_factory=_empty_provenance)
    created_at: str = ""

    def to_dict(self) -> dict[str, object]:
        return {
            "package_id": self.package_id,
            "schema_version": self.schema_version,
            "name": self.name,
            "version": self.version,
            "package_type": self.package_type,
            "source_kind": self.source_kind,
            "source_hash": self.source_hash,
            "description_hash": self.description_hash,
            "capability_categories": list(self.capability_categories),
            "permission_categories": list(self.permission_categories),
            "required_guardrails": list(self.required_guardrails),
            "supported_agents": list(self.supported_agents),
            "supported_task_categories": list(self.supported_task_categories),
            "provenance": dict(self.provenance),
            "created_at": self.created_at,
        }


def build_manifest(
    *,
    name: str,
    version: str = "1.0.0",
    package_type: str = "unknown",
    source_kind: str = "unknown",
    source_hash: str = "",
    description_hash: str = "",
    capability_categories: tuple[str, ...] = (),
    permission_categories: tuple[str, ...] = (),
    required_guardrails: tuple[str, ...] = (),
    supported_agents: tuple[str, ...] = (),
    supported_task_categories: tuple[str, ...] = (),
    provenance: dict[str, object] | None = None,
) -> PackageManifest:
    created = datetime.now(UTC).isoformat()
    return PackageManifest(
        package_id=make_id("ctpkg", [name, version, source_hash or name]),
        schema_version=SCHEMA_VERSION,
        name=name,
        version=version,
        package_type=package_type,
        source_kind=source_kind,
        source_hash=source_hash,
        description_hash=description_hash,
        capability_categories=capability_categories,
        permission_categories=permission_categories,
        required_guardrails=required_guardrails,
        supported_agents=supported_agents,
        supported_task_categories=supported_task_categories,
        provenance=dict(provenance or {}),
        created_at=created,
    )


def manifest_from_dict(raw: dict[str, object]) -> PackageManifest:
    provenance = raw.get("provenance", {})
    return PackageManifest(
        package_id=str(raw.get("package_id", "")),
        schema_version=str(raw.get("schema_version", SCHEMA_VERSION)),
        name=str(raw.get("name", "")),
        version=str(raw.get("version", "0.0.0")),
        package_type=str(raw.get("package_type", "unknown")),
        source_kind=str(raw.get("source_kind", "unknown")),
        source_hash=str(raw.get("source_hash", "")),
        description_hash=str(raw.get("description_hash", "")),
        capability_categories=tuple(
            str(x) for x in cast("list[object]", raw.get("capability_categories", []))),
        permission_categories=tuple(
            str(x) for x in cast("list[object]", raw.get("permission_categories", []))),
        required_guardrails=tuple(
            str(x) for x in cast("list[object]", raw.get("required_guardrails", []))),
        supported_agents=tuple(
            str(x) for x in cast("list[object]", raw.get("supported_agents", []))),
        supported_task_categories=tuple(
            str(x) for x in cast("list[object]", raw.get("supported_task_categories", []))),
        provenance=cast("dict[str, object]", provenance) if isinstance(provenance, dict) else {},
        created_at=str(raw.get("created_at", "")),
    )


def validate_manifest(manifest: PackageManifest) -> list[str]:
    errors: list[str] = []
    if not manifest.package_id.startswith("ctpkg_"):
        errors.append("package_id must start with ctpkg_")
    if not _NAME.match(manifest.name):
        errors.append("name must be lowercase kebab-case (2-64 chars)")
    if not _SEMVER.match(manifest.version):
        errors.append(f"version must be semantic (x.y.z): {manifest.version}")
    if manifest.package_type not in PACKAGE_TYPES:
        errors.append(f"invalid package_type: {manifest.package_type}")
    if manifest.source_kind not in SOURCE_KINDS:
        errors.append(f"invalid source_kind: {manifest.source_kind}")
    bad_perms = [p for p in manifest.permission_categories if p not in PERMISSION_CATEGORIES]
    if bad_perms:
        errors.append(f"invalid permission categories: {', '.join(bad_perms)}")
    return errors


def with_provenance(manifest: PackageManifest, provenance: dict[str, object]) -> PackageManifest:
    from dataclasses import replace

    return replace(manifest, provenance=dict(provenance))


def explain_manifest(manifest: PackageManifest) -> str:
    return (
        f"Package {manifest.package_id} '{manifest.name}@{manifest.version}' "
        f"({manifest.package_type}, source {manifest.source_kind}): "
        f"{len(manifest.capability_categories)} capabilities, "
        f"{len(manifest.permission_categories)} permission categories."
    )
