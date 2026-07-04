"""Skill-BOM generation and verification (Phase 9).

Generates a bill of materials for a package: hashes of the manifest, every content file (SKILL.md,
playbook.yaml, scripts, assets, templates), MCP/tool references, required policies, verification
fixtures, source evidence, and dependency references. Verification recomputes hashes; a tampered or
missing asset fails. Public-safe: names and hashes only.
"""

from __future__ import annotations

import html
from dataclasses import dataclass
from typing import cast

from codetrials.skillchain.common import hash_obj, make_id, sha
from codetrials.skillchain.package import LoadedPackage


@dataclass(frozen=True, slots=True)
class SkillBom:
    bom_id: str
    package_id: str
    schema_version: str
    manifest_hash: str
    component_hashes: dict[str, str]
    provenance_hash: str

    def to_dict(self) -> dict[str, object]:
        return {
            "bom_id": self.bom_id,
            "package_id": self.package_id,
            "schema_version": self.schema_version,
            "manifest_hash": self.manifest_hash,
            "component_hashes": dict(self.component_hashes),
            "provenance_hash": self.provenance_hash,
        }


def generate_sbom(package: LoadedPackage) -> SkillBom:
    component_hashes = {f"content/{name}": sha(text)
                        for name, text in sorted(package.content.items())}
    manifest_hash = hash_obj(package.manifest.to_dict())
    provenance_hash = hash_obj(package.provenance) if package.provenance else ""
    return SkillBom(
        bom_id=make_id("ctbom", [package.manifest.package_id, sorted(component_hashes)]),
        package_id=package.manifest.package_id,
        schema_version="1.0",
        manifest_hash=manifest_hash,
        component_hashes=component_hashes,
        provenance_hash=provenance_hash,
    )


def sbom_from_dict(raw: dict[str, object]) -> SkillBom:
    components_raw = raw.get("component_hashes", {})
    components = {str(k): str(v) for k, v in cast("dict[str, object]", components_raw).items()} \
        if isinstance(components_raw, dict) else {}
    return SkillBom(
        bom_id=str(raw.get("bom_id", "")),
        package_id=str(raw.get("package_id", "")),
        schema_version=str(raw.get("schema_version", "1.0")),
        manifest_hash=str(raw.get("manifest_hash", "")),
        component_hashes=components,
        provenance_hash=str(raw.get("provenance_hash", "")),
    )


def verify_sbom(bom: SkillBom, package: LoadedPackage) -> dict[str, object]:
    """Recompute hashes from the package and compare with the BOM."""
    mismatches: list[str] = []
    missing: list[str] = []
    if hash_obj(package.manifest.to_dict()) != bom.manifest_hash:
        mismatches.append("manifest")
    present = {f"content/{name}": sha(text) for name, text in package.content.items()}
    for name, recorded in bom.component_hashes.items():
        if name not in present:
            missing.append(name)
        elif present[name] != recorded:
            mismatches.append(name)
    verified = not mismatches and not missing
    return {"verified": verified, "mismatches": mismatches, "missing": missing}


def explain_sbom(bom: SkillBom) -> str:
    return (
        f"Skill-BOM {bom.bom_id} for {bom.package_id}: "
        f"{len(bom.component_hashes)} components + manifest bound by hash."
    )


def sbom_report_html(bom: SkillBom) -> str:
    rows = "".join(
        f"<tr><td>{html.escape(name)}</td><td><code>{html.escape(h[:16])}…</code></td></tr>"
        for name, h in sorted(bom.component_hashes.items())
    ) or "<tr><td colspan='2'>No components</td></tr>"
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Skill-BOM</title></head><body><h1>Skill-BOM</h1>"
        f"<p>Package: {html.escape(bom.package_id)}</p>"
        "<table border='1' cellpadding='6'><tr><th>Component</th>"
        f"<th>Hash</th></tr>{rows}</table>"
        "<p><em>Hashes only; no raw content.</em></p></body></html>\n"
    )
