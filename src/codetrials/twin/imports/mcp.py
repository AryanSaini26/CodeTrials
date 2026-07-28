"""MCP tool-model draft import."""

from __future__ import annotations

from typing import cast

from codetrials.twin.imports.common import anonymous_category, artifact_hash
from codetrials.twin.imports.models import DraftTransition, ModelImportDraft


def import_mcp_tools(document: dict[str, object]) -> ModelImportDraft:
    raw_tools = document.get("tools", [])
    if not isinstance(raw_tools, list):
        raise ValueError("MCP tools must be an array")
    tools = cast("list[object]", raw_tools)
    transitions: list[DraftTransition] = []
    for index, raw_tool in enumerate(tools):
        if not isinstance(raw_tool, dict):
            continue
        tool = cast("dict[str, object]", raw_tool)
        annotations = tool.get("annotations", {})
        typed_annotations = (
            cast("dict[str, object]", annotations) if isinstance(annotations, dict) else {}
        )
        read_only = typed_annotations.get("readOnlyHint") is True
        transitions.append(
            DraftTransition(
                transition_category=f"mcp_tool_{index}",
                participant_category="mcp_server",
                resource_category=anonymous_category("tool-resource", tool.get("name", index)),
                effect_category="read_only" if read_only else "unknown",
                limitation_categories=(
                    "mcp_annotations_untrusted",
                    "tool_behavior_requires_review",
                ),
            )
        )
    return ModelImportDraft(
        import_type="mcp",
        artifact_hash=artifact_hash(document),
        participant_categories=("mcp_server",),
        resource_categories=tuple(
            sorted({item.resource_category for item in transitions})
        ),
        transitions=tuple(transitions),
        limitations=("tool_declarations_untrusted", "requires_human_review"),
    )
