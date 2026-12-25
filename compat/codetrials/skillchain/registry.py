"""Local private registry (Phase 15).

A local, offline, private registry for Skillchain packages. Publish is confirm-gated and stores the
package alongside its signature, SBOM, and provenance. Duplicate versions are blocked unless an
override is confirmed. Search/list/show operate on public metadata only. No network calls.
"""

from __future__ import annotations

import json
import shutil
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from codetrials.skillchain.package import LoadedPackage, load_package, write_package
from codetrials.skillchain.provenance import generate_provenance, sign_package
from codetrials.skillchain.sbom import generate_sbom


class RegistryError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class RegistryEntry:
    name: str
    version: str
    package_id: str
    package_type: str
    content_hash: str
    signature_status: str
    published_at: str

    def to_dict(self) -> dict[str, object]:
        return {
            "name": self.name,
            "version": self.version,
            "package_id": self.package_id,
            "package_type": self.package_type,
            "content_hash": self.content_hash,
            "signature_status": self.signature_status,
            "published_at": self.published_at,
        }


def _index_path(registry: Path) -> Path:
    return registry / "index.json"


def init_registry(registry: Path) -> Path:
    for sub in ("packages", "signatures", "sboms", "provenance", "advisories", "revocations"):
        (registry / sub).mkdir(parents=True, exist_ok=True)
    if not _index_path(registry).is_file():
        _index_path(registry).write_text(
            json.dumps({"schema_version": "1.0", "entries": []}, indent=2) + "\n",
            encoding="utf-8")
    return registry


def _read_index(registry: Path) -> dict[str, object]:
    path = _index_path(registry)
    if not path.is_file():
        return {"schema_version": "1.0", "entries": []}
    return cast("dict[str, object]", json.loads(path.read_text(encoding="utf-8")))


def _entries(registry: Path) -> list[dict[str, object]]:
    raw = _read_index(registry).get("entries", [])
    return [cast("dict[str, object]", e) for e in cast("list[object]", raw) if isinstance(e, dict)]


def publish_package(
    package: LoadedPackage, registry: Path, *, confirm: bool = False, override: bool = False,
) -> RegistryEntry:
    if not confirm:
        raise RegistryError("registry publish requires --confirm")
    init_registry(registry)
    name, version = package.manifest.name, package.manifest.version
    entries = _entries(registry)
    existing = [e for e in entries if e.get("name") == name and e.get("version") == version]
    if existing and not override:
        raise RegistryError(
            f"{name}@{version} already published; pass override to replace")

    from dataclasses import replace

    provenance = package.provenance or generate_provenance(package).to_dict()
    with_provenance = replace(package, provenance=provenance)
    signature = package.signature or sign_package(with_provenance)
    signed = replace(with_provenance, signature=signature)
    sbom = generate_sbom(signed)

    key = f"{name}-{version}"
    write_package(signed, registry / "packages" / f"{key}.ctskill")
    (registry / "signatures" / f"{key}.json").write_text(
        json.dumps(signature, indent=2) + "\n", encoding="utf-8")
    (registry / "sboms" / f"{key}.json").write_text(
        json.dumps(sbom.to_dict(), indent=2) + "\n", encoding="utf-8")
    (registry / "provenance" / f"{key}.json").write_text(
        json.dumps(provenance, indent=2) + "\n", encoding="utf-8")

    entry = RegistryEntry(
        name=name, version=version, package_id=package.manifest.package_id,
        package_type=package.manifest.package_type, content_hash=package.content_hash(),
        signature_status=str(signature.get("status", "package_signed")),
        published_at=datetime.now(UTC).isoformat())
    entries = [e for e in entries if not (e.get("name") == name and e.get("version") == version)]
    entries.append(entry.to_dict())
    _index_path(registry).write_text(
        json.dumps({"schema_version": "1.0", "entries": entries}, indent=2) + "\n",
        encoding="utf-8")
    return entry


def list_registry(registry: Path) -> list[dict[str, object]]:
    return _entries(registry)


def search_registry(registry: Path, query: str) -> list[dict[str, object]]:
    query = query.lower()
    return [e for e in _entries(registry)
            if query in str(e.get("name", "")).lower()
            or query in str(e.get("package_type", "")).lower()]


def show_registry_package(registry: Path, name: str) -> dict[str, object]:
    matches = sorted(
        (e for e in _entries(registry) if e.get("name") == name),
        key=lambda e: str(e.get("version")))
    if not matches:
        raise RegistryError(f"package not found: {name}")
    return {"name": name, "versions": matches, "latest": matches[-1]}


def load_registry_package(registry: Path, name: str, version: str | None = None) -> LoadedPackage:
    matches = [e for e in _entries(registry) if e.get("name") == name]
    if version is not None:
        matches = [e for e in matches if e.get("version") == version]
    if not matches:
        raise RegistryError(f"package not found in registry: {name}")
    chosen = sorted(matches, key=lambda e: str(e.get("version")))[-1]
    key = f"{name}-{chosen.get('version')}"
    return load_package(registry / "packages" / f"{key}.ctskill")


def registry_versions(registry: Path, name: str) -> list[str]:
    return sorted(str(e.get("version")) for e in _entries(registry) if e.get("name") == name)


def remove_registry_version(
    registry: Path, name: str, version: str, *, confirm: bool = False,
) -> bool:
    if not confirm:
        raise RegistryError("removing a registry version requires --confirm")
    entries = _entries(registry)
    remaining = [e for e in entries
                 if not (e.get("name") == name and e.get("version") == version)]
    if len(remaining) == len(entries):
        return False
    key = f"{name}-{version}"
    for sub, ext in (("packages", ".ctskill"), ("signatures", ".json"),
                     ("sboms", ".json"), ("provenance", ".json")):
        target = registry / sub / f"{key}{ext}"
        if target.exists():
            target.unlink()
    _index_path(registry).write_text(
        json.dumps({"schema_version": "1.0", "entries": remaining}, indent=2) + "\n",
        encoding="utf-8")
    return True


def clean_registry(registry: Path, *, confirm: bool) -> bool:
    if registry.is_dir() and confirm:
        shutil.rmtree(registry)
        return True
    return False
