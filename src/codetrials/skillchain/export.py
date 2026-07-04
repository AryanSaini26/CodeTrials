"""Cross-agent export and interop manifests (Phases 22-23).

Exports a package to common agent-skill formats (Anthropic-style skill, Codex-style skill,
AGENTS.md) and interop manifests (MCP manifest, A2A agent card). Only safe, verified metadata and
contracts are exported — never private raw content — and lossy exports are flagged with warnings.
Public-safe by construction.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import cast

from codetrials.skillchain.package import LoadedPackage

EXPORT_FORMATS: tuple[str, ...] = (
    "anthropic-skill", "codex-skill", "agents-md", "mcp-manifest", "a2a-card",
)

_LIMITATION = (
    "Exported from a CodeTrials Skillchain package. This artifact carries metadata and contracts "
    "only. Policy gates, guardrails, signatures, and proofs are NOT preserved in this format — "
    "install via CodeTrials to retain verification."
)


@dataclass(frozen=True, slots=True)
class ExportResult:
    package_id: str
    export_format: str
    files: dict[str, str]
    lossy: bool
    warnings: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "package_id": self.package_id,
            "export_format": self.export_format,
            "files": dict(self.files),
            "lossy": self.lossy,
            "warnings": list(self.warnings),
        }


def _anthropic_skill(package: LoadedPackage) -> ExportResult:
    manifest = package.manifest
    frontmatter = (
        "---\n"
        f"name: {manifest.name}\n"
        f"description: Verified CodeTrials skill ({manifest.package_type}).\n"
        "---\n\n"
        f"# {manifest.name}\n\n"
        f"> {_LIMITATION}\n\n"
        "## Required guardrails\n\n"
        + "".join(f"- {g}\n" for g in manifest.required_guardrails or ("standard",))
        + "\n## Required permissions\n\n"
        + "".join(f"- {p}\n" for p in manifest.permission_categories or ("read_repo",))
    )
    return ExportResult(
        package_id=manifest.package_id, export_format="anthropic-skill",
        files={"SKILL.md": frontmatter}, lossy=True,
        warnings=("policy, signature, and proof semantics are not represented in a plain skill",))


def _codex_skill(package: LoadedPackage) -> ExportResult:
    manifest = package.manifest
    representable = manifest.source_kind in {"skill_md", "workgraph_playbook"}
    warnings = (() if representable
                else ("package type is not fully representable as a codex skill",))
    body = (
        f"# {manifest.name}\n\n{_LIMITATION}\n\n"
        f"Permissions: {', '.join(manifest.permission_categories) or 'read_repo'}\n"
    )
    return ExportResult(
        package_id=manifest.package_id, export_format="codex-skill",
        files={"skill.md": body}, lossy=True, warnings=warnings)


def _agents_md(package: LoadedPackage) -> ExportResult:
    manifest = package.manifest
    body = (
        "# AGENTS.md\n\n"
        f"## {manifest.name} ({manifest.package_type})\n\n"
        f"{_LIMITATION}\n\n"
        f"- Capabilities: {', '.join(manifest.capability_categories) or 'unknown'}\n"
        f"- Permissions: {', '.join(manifest.permission_categories) or 'read_repo'}\n"
        f"- Guardrails: {', '.join(manifest.required_guardrails) or 'standard'}\n"
    )
    return ExportResult(
        package_id=manifest.package_id, export_format="agents-md",
        files={"AGENTS.md": body}, lossy=True,
        warnings=("AGENTS.md cannot carry signatures or proofs",))


def _mcp_manifest(package: LoadedPackage) -> ExportResult:
    from codetrials.skillchain.tools import analyze_tools

    manifest = package.manifest
    analysis = analyze_tools(package)
    payload = {
        "schema": "mcp-manifest/1.0",
        "name": manifest.name,
        "version": manifest.version,
        "permission_categories": list(manifest.permission_categories),
        "requires_approval": analysis.requires_approval,
        "tools": [{"tool_category": t.tool_category, "risk_bucket": t.risk_bucket,
                   "requires_approval": t.requires_approval} for t in analysis.tools],
        "proof_reference": manifest.source_hash,
        "limitations": _LIMITATION,
    }
    return ExportResult(
        package_id=manifest.package_id, export_format="mcp-manifest",
        files={"mcp-manifest.json": json.dumps(payload, indent=2) + "\n"},
        lossy=False, warnings=())


def _a2a_card(package: LoadedPackage) -> ExportResult:
    manifest = package.manifest
    payload = {
        "schema": "a2a-agent-card/1.0",
        "name": manifest.name,
        "version": manifest.version,
        "capabilities": list(manifest.capability_categories),
        "permission_categories": list(manifest.permission_categories),
        "required_guardrails": list(manifest.required_guardrails),
        "signature_reference": manifest.source_hash,
        "limitations": _LIMITATION,
    }
    return ExportResult(
        package_id=manifest.package_id, export_format="a2a-card",
        files={"agent-card.json": json.dumps(payload, indent=2) + "\n"},
        lossy=False, warnings=())


_EXPORTERS = {
    "anthropic-skill": _anthropic_skill,
    "codex-skill": _codex_skill,
    "agents-md": _agents_md,
    "mcp-manifest": _mcp_manifest,
    "a2a-card": _a2a_card,
}


class ExportError(ValueError):
    pass


def export_package(package: LoadedPackage, export_format: str) -> ExportResult:
    if export_format not in _EXPORTERS:
        raise ExportError(f"unknown export format: {export_format}")
    return _EXPORTERS[export_format](package)


def validate_interop_manifest(text: str) -> list[str]:
    errors: list[str] = []
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as error:
        return [f"invalid JSON: {error}"]
    if not isinstance(payload, dict):
        return ["manifest must be an object"]
    manifest = cast("dict[str, object]", payload)
    schema = str(manifest.get("schema", ""))
    if not schema.startswith(("mcp-manifest/", "a2a-agent-card/")):
        errors.append("unrecognized interop schema")
    if "name" not in manifest:
        errors.append("manifest missing name")
    if "limitations" not in manifest:
        errors.append("manifest missing limitations")
    return errors


def explain_export(result: ExportResult) -> str:
    return (
        f"Export {result.export_format} for {result.package_id}: {len(result.files)} file(s), "
        f"lossy={result.lossy}, {len(result.warnings)} warning(s)."
    )
