"""Skillset and bundle support (Phase 6).

Groups related skills/playbooks with shared assets into one ``.ctskillset``. Detects duplicate skill
names and package conflicts. Shared assets are represented by hash only. Public-safe: ids, hashes,
categories, and rule buckets.
"""

from __future__ import annotations

import json
import zipfile
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from codetrials.skillchain.common import hash_obj, make_id, sha
from codetrials.skillchain.package import LoadedPackage, load_package


class SkillsetError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class Skillset:
    skillset_id: str
    schema_version: str
    packages: tuple[dict[str, object], ...]
    shared_assets: tuple[str, ...]
    shared_vocabulary_hash: str
    compatibility_rules: tuple[str, ...]
    created_at: str

    def to_dict(self) -> dict[str, object]:
        return {
            "skillset_id": self.skillset_id,
            "schema_version": self.schema_version,
            "packages": [dict(p) for p in self.packages],
            "shared_assets": list(self.shared_assets),
            "shared_vocabulary_hash": self.shared_vocabulary_hash,
            "compatibility_rules": list(self.compatibility_rules),
            "created_at": self.created_at,
        }


def _package_entry(package: LoadedPackage) -> dict[str, object]:
    return {
        "package_id": package.manifest.package_id,
        "name": package.manifest.name,
        "version": package.manifest.version,
        "package_type": package.manifest.package_type,
        "content_hash": package.content_hash(),
    }


def build_skillset(
    packages: list[LoadedPackage], *, shared_assets: dict[str, str] | None = None,
) -> Skillset:
    if not packages:
        raise SkillsetError("skillset requires at least one package")
    entries = [_package_entry(p) for p in packages]
    names = [str(e["name"]) for e in entries]
    duplicates = sorted({n for n in names if names.count(n) > 1})
    if duplicates:
        raise SkillsetError(f"duplicate skill names: {', '.join(duplicates)}")
    conflicts = _detect_conflicts(packages)
    if conflicts:
        raise SkillsetError(f"conflicting packages: {', '.join(conflicts)}")
    assets = shared_assets or {}
    asset_hashes = {n: sha(v) for n, v in sorted(assets.items())}
    return Skillset(
        skillset_id=make_id("ctskillset", sorted(str(e["package_id"]) for e in entries)),
        schema_version="1.0",
        packages=tuple(entries),
        shared_assets=tuple(sorted(asset_hashes)),
        shared_vocabulary_hash=hash_obj(asset_hashes),
        compatibility_rules=tuple(
            f"require:{cat}"
            for cat in sorted({str(c) for p in packages
                               for c in p.manifest.capability_categories})),
        created_at=datetime.now(UTC).isoformat(),
    )


def _detect_conflicts(packages: list[LoadedPackage]) -> list[str]:
    """A conflict is two packages of the same name+version but different content hashes."""
    seen: dict[tuple[str, str], str] = {}
    conflicts: list[str] = []
    for package in packages:
        key = (package.manifest.name, package.manifest.version)
        content_hash = package.content_hash()
        if key in seen and seen[key] != content_hash:
            conflicts.append(f"{key[0]}@{key[1]}")
        else:
            seen[key] = content_hash
    return sorted(set(conflicts))


def build_skillset_from_dir(directory: Path) -> Skillset:
    if not directory.is_dir():
        raise SkillsetError(f"not a directory: {directory}")
    packages = [load_package(p) for p in sorted(directory.glob("*.ctskill"))]
    if not packages:
        raise SkillsetError(f"no .ctskill packages found in {directory}")
    shared: dict[str, str] = {}
    assets_dir = directory / "shared-assets"
    if assets_dir.is_dir():
        for asset in sorted(assets_dir.glob("**/*")):
            if asset.is_file():
                shared[asset.name] = asset.read_text(encoding="utf-8", errors="ignore")
    return build_skillset(packages, shared_assets=shared)


def validate_skillset(skillset: Skillset) -> list[str]:
    errors: list[str] = []
    if not skillset.skillset_id.startswith("ctskillset_"):
        errors.append("skillset_id must start with ctskillset_")
    if not skillset.packages:
        errors.append("skillset has no packages")
    names = [str(p.get("name")) for p in skillset.packages]
    if len(names) != len(set(names)):
        errors.append("duplicate skill names present")
    return errors


def skillset_from_dict(raw: dict[str, object]) -> Skillset:
    packages_raw = raw.get("packages", [])
    packages = tuple(
        cast("dict[str, object]", p) for p in cast("list[object]", packages_raw)
        if isinstance(p, dict))
    return Skillset(
        skillset_id=str(raw.get("skillset_id", "")),
        schema_version=str(raw.get("schema_version", "1.0")),
        packages=packages,
        shared_assets=tuple(str(x) for x in cast("list[object]", raw.get("shared_assets", []))),
        shared_vocabulary_hash=str(raw.get("shared_vocabulary_hash", "")),
        compatibility_rules=tuple(
            str(x) for x in cast("list[object]", raw.get("compatibility_rules", []))),
        created_at=str(raw.get("created_at", "")),
    )


def write_skillset(
    skillset: Skillset, packages: list[LoadedPackage], out_path: Path,
    *, shared_assets: dict[str, str] | None = None,
) -> Path:
    from codetrials.skillchain.package import write_package

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("skillset.json", json.dumps(skillset.to_dict(), indent=2))
        for package in packages:
            tmp = out_path.parent / f"_tmp-{package.manifest.name}.ctskill"
            write_package(package, tmp)
            archive.write(tmp, f"packages/{package.manifest.name}.ctskill")
            tmp.unlink()
        for name, text in (shared_assets or {}).items():
            archive.writestr(f"shared-assets/{name}", text)
    return out_path


def inspect_skillset(out_path: Path) -> dict[str, object]:
    with zipfile.ZipFile(out_path, "r") as archive:
        manifest = cast("dict[str, object]", json.loads(archive.read("skillset.json")))
    return manifest


def explain_skillset(skillset: Skillset) -> str:
    return (
        f"Skillset {skillset.skillset_id}: {len(skillset.packages)} packages, "
        f"{len(skillset.shared_assets)} shared assets, "
        f"{len(skillset.compatibility_rules)} compatibility rules."
    )
