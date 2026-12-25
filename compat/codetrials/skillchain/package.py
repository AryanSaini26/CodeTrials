"""Package creation, loading, inspection, and unpacking (Phase 4).

A ``.ctskill`` package is a zip archive with ``manifest.json``, ``content/<name>`` payload files,
and optional ``provenance.json`` / ``signature.json``. Packages wrap verified WorkGraph playbooks
and imported agent skills. Failed-source playbooks are rejected; sensitive playbooks carry stricter
permission metadata. Public metadata excludes forbidden data (source is referenced by hash only).
"""

from __future__ import annotations

import json
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from codetrials.skillchain.common import canonical, hash_obj, sha
from codetrials.skillchain.manifest import PackageManifest, build_manifest, manifest_from_dict
from codetrials.skillchain.reasons import SENSITIVE_PERMISSIONS
from codetrials.workgraph.playbook import load_playbook, validate_playbook, verify_playbook

_SENSITIVE_DOMAINS = frozenset({"payment", "auth", "security", "ci", "infra", "data"})

# Map WorkGraph node types to Skillchain permission categories.
_NODE_PERMISSIONS: dict[str, tuple[str, ...]] = {
    "database_migration": ("write_repo", "modify_infra", "write_files"),
    "data_model": ("write_repo", "write_files"),
    "backend_api": ("write_repo", "open_pr", "write_files"),
    "frontend_ui": ("write_repo", "write_files"),
    "test_generation": ("run_tests", "write_files"),
    "integration_test": ("run_tests",),
    "security_validation": ("read_repo", "modify_auth"),
    "dependency_update": ("modify_dependencies", "write_files"),
    "ci_update": ("modify_ci",),
    "documentation": ("write_files",),
    "release_assurance": ("release_action",),
    "incident_sensitive": ("incident_action",),
    "integration": ("open_pr", "write_repo"),
}


class PackageError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class LoadedPackage:
    manifest: PackageManifest
    content: dict[str, str]
    provenance: dict[str, object] | None = None
    signature: dict[str, object] | None = None

    def content_hash(self) -> str:
        return sha(canonical({k: sha(v) for k, v in sorted(self.content.items())}))

    def public_metadata(self) -> dict[str, object]:
        return {
            "manifest": self.manifest.to_dict(),
            "content_names": sorted(self.content.keys()),
            "content_hash": self.content_hash(),
            "has_provenance": self.provenance is not None,
            "has_signature": self.signature is not None,
        }


def _infer_playbook_permissions(node_types: tuple[str, ...], sensitive: bool) -> tuple[str, ...]:
    perms: list[str] = ["read_repo"]
    for node_type in node_types:
        perms.extend(_NODE_PERMISSIONS.get(node_type, ()))
    if sensitive:
        perms.append("open_pr")
    return tuple(dict.fromkeys(perms))


def create_package_from_playbook(
    playbook_yaml: str, *, name: str = "", version: str = "1.0.0"
) -> LoadedPackage:
    """Package a verified WorkGraph playbook. Failed/rejected playbooks are rejected."""
    playbook = load_playbook(playbook_yaml)
    errors = validate_playbook(playbook)
    if errors:
        raise PackageError(f"malformed playbook: {'; '.join(errors)}")
    verdict = verify_playbook(playbook)
    if not verdict.get("verified"):
        raise PackageError("cannot package an unverified/failed-source playbook")
    if playbook.status == "playbook_rejected":
        raise PackageError("cannot package a rejected playbook")

    sensitive = any(d in _SENSITIVE_DOMAINS for d in playbook.applicable_risk_domains) or \
        playbook.human_approval_required_for_sensitive_domains
    permissions = _infer_playbook_permissions(playbook.node_types, sensitive)
    guardrails = playbook.required_guardrails
    if sensitive and "human_required" not in guardrails:
        guardrails = (*guardrails, "human_required")

    manifest = build_manifest(
        name=name or playbook.name or "workgraph-playbook",
        version=version,
        package_type="workgraph_playbook",
        source_kind="workgraph_playbook",
        source_hash=hash_obj({k: sha(v) for k, v in {"playbook.yaml": playbook_yaml}.items()}),
        description_hash=hash_obj({"name": playbook.name}),
        capability_categories=playbook.applicable_requirement_categories,
        permission_categories=permissions,
        required_guardrails=guardrails,
        supported_task_categories=playbook.applicable_requirement_categories,
        provenance={
            "source_playbook_id": playbook.playbook_id,
            "source_workgraph_hash": playbook.source_workgraph_hash,
            "source_kind": "workgraph_playbook",
        },
    )
    return LoadedPackage(manifest=manifest, content={"playbook.yaml": playbook_yaml})


def make_package(
    manifest: PackageManifest, content: dict[str, str], *,
    provenance: dict[str, object] | None = None, signature: dict[str, object] | None = None,
) -> LoadedPackage:
    return LoadedPackage(manifest=manifest, content=dict(content),
                         provenance=provenance, signature=signature)


def sensitive_permissions(manifest: PackageManifest) -> tuple[str, ...]:
    return tuple(p for p in manifest.permission_categories if p in SENSITIVE_PERMISSIONS)


def write_package(package: LoadedPackage, out_path: Path) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("manifest.json", json.dumps(package.manifest.to_dict(), indent=2))
        for name, text in sorted(package.content.items()):
            archive.writestr(f"content/{name}", text)
        if package.provenance is not None:
            archive.writestr("provenance.json", json.dumps(package.provenance, indent=2))
        if package.signature is not None:
            archive.writestr("signature.json", json.dumps(package.signature, indent=2))
    return out_path


def load_package(path: Path) -> LoadedPackage:
    if not path.is_file():
        raise PackageError(f"package not found: {path}")
    with zipfile.ZipFile(path, "r") as archive:
        names = archive.namelist()
        if "manifest.json" not in names:
            raise PackageError("package missing manifest.json")
        manifest = manifest_from_dict(
            cast("dict[str, object]", json.loads(archive.read("manifest.json"))))
        content: dict[str, str] = {}
        for name in names:
            if name.startswith("content/") and not name.endswith("/"):
                content[name[len("content/"):]] = archive.read(name).decode("utf-8")
        provenance: dict[str, object] | None = None
        signature: dict[str, object] | None = None
        if "provenance.json" in names:
            provenance = cast("dict[str, object]", json.loads(archive.read("provenance.json")))
        if "signature.json" in names:
            signature = cast("dict[str, object]", json.loads(archive.read("signature.json")))
    return LoadedPackage(manifest=manifest, content=content,
                         provenance=provenance, signature=signature)


def inspect_package(path: Path) -> dict[str, object]:
    return load_package(path).public_metadata()


def unpack_package(path: Path, out_dir: Path) -> Path:
    package = load_package(path)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "manifest.json").write_text(
        json.dumps(package.manifest.to_dict(), indent=2) + "\n", encoding="utf-8")
    content_dir = out_dir / "content"
    content_dir.mkdir(exist_ok=True)
    for name, text in package.content.items():
        (content_dir / name).parent.mkdir(parents=True, exist_ok=True)
        (content_dir / name).write_text(text, encoding="utf-8")
    if package.provenance is not None:
        (out_dir / "provenance.json").write_text(
            json.dumps(package.provenance, indent=2) + "\n", encoding="utf-8")
    return out_dir
