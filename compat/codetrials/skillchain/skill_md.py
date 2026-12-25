"""SKILL.md parsing and import (Phase 5).

Parses an agent skill file (YAML frontmatter + body) into a public-safe structured summary and
imports it as a Skillchain package. Raw body text is never emitted publicly — only hashes,
categories, and counts. Dangerous snippets are hashed here and detected later by the scanner.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

import yaml

from codetrials.skillchain.common import hash_obj, public_summary, sha
from codetrials.skillchain.manifest import PackageManifest, build_manifest
from codetrials.skillchain.package import LoadedPackage

# Body markers that hint at command/tool usage (detected structurally, not executed).
_COMMAND_MARKERS = ("```bash", "```sh", "```shell", "$ ", "curl ", "npm ", "pip ", "uv ")
_TOOL_MARKERS = ("mcp", "tool:", "use_tool", "server:", "@tool")


class SkillParseError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class ParsedSkill:
    name: str
    schema_version: str
    has_frontmatter: bool
    description_summary: str
    description_hash: str
    body_hash: str
    section_count: int
    command_snippet_count: int
    tool_reference_count: int
    asset_hashes: dict[str, str]
    frontmatter_keys: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "name": self.name,
            "schema_version": self.schema_version,
            "has_frontmatter": self.has_frontmatter,
            "description_summary": self.description_summary,
            "description_hash": self.description_hash,
            "body_hash": self.body_hash,
            "section_count": self.section_count,
            "command_snippet_count": self.command_snippet_count,
            "tool_reference_count": self.tool_reference_count,
            "asset_hashes": dict(self.asset_hashes),
            "frontmatter_keys": list(self.frontmatter_keys),
        }


def _split_frontmatter(text: str) -> tuple[dict[str, object], str, bool]:
    stripped = text.lstrip("﻿")
    if stripped.startswith("---"):
        parts = stripped.split("---", 2)
        if len(parts) == 3:
            try:
                loaded = yaml.safe_load(parts[1])
            except yaml.YAMLError as error:
                raise SkillParseError(f"malformed YAML frontmatter: {error}") from error
            front = cast("dict[str, object]", loaded) if isinstance(loaded, dict) else {}
            return front, parts[2], True
    return {}, stripped, False


def parse_skill(
    text: str, *, name: str = "", assets: dict[str, str] | None = None
) -> ParsedSkill:
    front, body, has_front = _split_frontmatter(text)
    resolved_name = (name or str(front.get("name", "")) or "imported-skill").strip().lower()
    description = str(front.get("description", ""))
    sections = sum(1 for line in body.splitlines() if line.strip().startswith("#"))
    lowered = body.lower()
    commands = sum(lowered.count(marker) for marker in _COMMAND_MARKERS)
    tools = sum(lowered.count(marker) for marker in _TOOL_MARKERS)
    asset_hashes = {n: sha(v) for n, v in sorted((assets or {}).items())}
    return ParsedSkill(
        name=resolved_name,
        schema_version="1.0",
        has_frontmatter=has_front,
        description_summary=public_summary(description or resolved_name),
        description_hash=hash_obj({"description": description}),
        body_hash=hash_obj({"body": body}),
        section_count=sections,
        command_snippet_count=commands,
        tool_reference_count=tools,
        asset_hashes=asset_hashes,
        frontmatter_keys=tuple(sorted(str(k) for k in front)),
    )


def validate_skill(parsed: ParsedSkill, *, require_frontmatter: bool = True) -> list[str]:
    errors: list[str] = []
    if require_frontmatter and not parsed.has_frontmatter:
        errors.append("SKILL.md is missing YAML frontmatter")
    if "name" not in parsed.frontmatter_keys and parsed.has_frontmatter:
        errors.append("frontmatter missing name")
    if "description" not in parsed.frontmatter_keys and parsed.has_frontmatter:
        errors.append("frontmatter missing description")
    return errors


def _skill_manifest(parsed: ParsedSkill, *, version: str) -> PackageManifest:
    permissions: list[str] = ["read_repo"]
    if parsed.command_snippet_count:
        permissions.append("run_shell")
    if parsed.tool_reference_count:
        permissions.append("use_mcp_tools")
    return build_manifest(
        name=parsed.name,
        version=version,
        package_type="agent_skill",
        source_kind="skill_md",
        source_hash=parsed.body_hash,
        description_hash=parsed.description_hash,
        capability_categories=("agent_skill",),
        permission_categories=tuple(dict.fromkeys(permissions)),
        supported_task_categories=("unknown",),
        provenance={"source_kind": "skill_md", "frontmatter": parsed.has_frontmatter},
    )


def create_package_from_skill(
    text: str, *, name: str = "", version: str = "1.0.0",
    assets: dict[str, str] | None = None, require_frontmatter: bool = True,
) -> LoadedPackage:
    parsed = parse_skill(text, name=name, assets=assets)
    errors = validate_skill(parsed, require_frontmatter=require_frontmatter)
    if errors and require_frontmatter:
        raise SkillParseError("; ".join(errors))
    manifest = _skill_manifest(parsed, version=version)
    content = {"SKILL.md": text}
    for asset_name, asset_text in (assets or {}).items():
        content[f"assets/{asset_name}"] = asset_text
    return LoadedPackage(manifest=manifest, content=content)


def explain_skill(parsed: ParsedSkill) -> str:
    return (
        f"Skill '{parsed.name}': frontmatter={parsed.has_frontmatter}, "
        f"{parsed.section_count} sections, {parsed.command_snippet_count} command snippets, "
        f"{parsed.tool_reference_count} tool references, {len(parsed.asset_hashes)} assets."
    )
