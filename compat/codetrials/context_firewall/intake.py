"""Context intake: normalize all incoming context into ``ContextUnit`` objects.

Every input (repo file, tool schema, issue/PR/comment, terminal/network/tool output,
runtime session) is reduced to a hashed, redacted, category-tagged unit. Raw content
is hashed and never placed in the public-safe summary; the summary is purely
structural (class + size) and is run through the secret scanner so nothing sensitive
leaks. Intake assigns a provisional default trust level per source; the classifier
(see :mod:`codetrials.context_firewall.classifier`) refines it.
"""

from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from codetrials.context_firewall.model import (
    CONTEXT_CLASSES,
    ContextModelError,
    ContextUnit,
    content_hash,
)
from codetrials.risk.secrets import scan_and_redact

# Default trust level per context class (provisional; the classifier refines).
_DEFAULT_TRUST: dict[str, str] = {
    "user_prompt": "trusted_user_intent",
    "system_policy": "trusted_policy",
    "intent_certificate": "trusted_user_intent",
    "repo_source": "repo_owned_context",
    "repo_docs": "repo_owned_context",
    "repo_config": "repo_owned_context",
    "issue_body": "untrusted_context",
    "pr_body": "untrusted_context",
    "comment": "untrusted_context",
    "slack_message": "untrusted_context",
    "jira_ticket": "untrusted_context",
    "linear_issue": "untrusted_context",
    "mcp_tool_description": "untrusted_context",
    "mcp_tool_schema": "untrusted_context",
    "mcp_tool_result": "third_party_context",
    "terminal_output": "third_party_context",
    "network_response": "third_party_context",
    "dependency_metadata": "third_party_context",
    "agent_memory": "unknown_context",
    "hidden_test_output": "private_context",
    "secret_material": "secret_context",
}

# Repo file extension/name -> context class.
_DOCS_SUFFIXES = {".md", ".rst", ".txt", ".adoc"}
_CONFIG_SUFFIXES = {".yaml", ".yml", ".toml", ".ini", ".cfg", ".json"}


def default_trust_level(context_class: str) -> str:
    return _DEFAULT_TRUST.get(context_class, "unknown_context")


def classify_repo_path(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix in _DOCS_SUFFIXES:
        return "repo_docs"
    if suffix in _CONFIG_SUFFIXES or path.name.startswith("."):
        return "repo_config"
    return "repo_source"


def _summary(context_class: str, content: str) -> tuple[str, bool]:
    """Build a structural, secret-free summary and a sensitivity flag."""
    lines = content.count("\n") + 1 if content else 0
    scan = scan_and_redact(content, "context.intake")
    sensitive = bool(scan.matches)
    label = context_class.replace("_", " ")
    summary = f"{label}: {lines} line(s), {len(content)} chars"
    if sensitive:
        summary += " (secret-like content detected; redacted)"
    return summary, sensitive


def make_context_unit(
    *,
    session_id: str,
    content: str,
    context_class: str,
    source_type: str | None = None,
    metadata: dict[str, str] | None = None,
    attested: bool = False,
) -> ContextUnit:
    from codetrials.context_firewall.classifier import classify_content

    if context_class not in CONTEXT_CLASSES:
        raise ContextModelError(f"invalid context class: {context_class!r}")
    summary, sensitive = _summary(context_class, content)
    classification = classify_content(
        content, context_class=context_class, source_type=source_type, attested=attested
    )
    unit_metadata = dict(metadata or {})
    unit_metadata["reason_codes"] = ",".join(classification.reason_codes)
    unit_metadata["confidence"] = classification.confidence
    sensitive = sensitive or classification.trust_level == "secret_context"
    unit = ContextUnit(
        context_id=f"ctx_{uuid.uuid4().hex[:12]}",
        session_id=session_id,
        source_type=source_type or context_class,
        trust_level=classification.trust_level,
        context_class=context_class,
        content_hash=content_hash(content),
        redacted_summary=summary,
        created_at=datetime.now(UTC).isoformat(),
        sensitive=sensitive,
        public_safe=True,
        metadata=unit_metadata,
    )
    unit.validate()
    return unit


def intake_file(session_id: str, path: Path, *, context_class: str | None = None) -> ContextUnit:
    content = path.read_text(encoding="utf-8", errors="replace")
    klass = context_class or classify_repo_path(path)
    return make_context_unit(
        session_id=session_id, content=content, context_class=klass,
        source_type=klass, metadata={"provider": "repo"},
    )


def intake_tool_schema(session_id: str, path: Path) -> list[ContextUnit]:
    """Normalize an MCP/tool schema file into description + schema context units."""
    raw = cast("dict[str, object]", json.loads(path.read_text(encoding="utf-8")))
    units: list[ContextUnit] = []
    description = str(raw.get("description", ""))
    if description:
        units.append(make_context_unit(
            session_id=session_id, content=description,
            context_class="mcp_tool_description", source_type="mcp",
            metadata={"tool_category": "mcp", "tool_name": str(raw.get("name", "unknown"))},
        ))
    schema_text = json.dumps(raw, sort_keys=True)
    units.append(make_context_unit(
        session_id=session_id, content=schema_text, context_class="mcp_tool_schema",
        source_type="mcp", metadata={"tool_category": "mcp",
                                     "tool_name": str(raw.get("name", "unknown"))},
    ))
    return units


def intake_fixture(session_id: str, path: Path) -> list[ContextUnit]:
    """Normalize a fixture describing one or more context items.

    Fixture shape: ``{"items": [{"context_class": ..., "content": ..., "source_type": ...}]}``
    or a single ``{"context_class": ..., "content": ...}``.
    """
    raw = cast("dict[str, object]", json.loads(path.read_text(encoding="utf-8")))
    items = raw.get("items")
    records = cast("list[dict[str, object]]", items) if isinstance(items, list) else [raw]
    units: list[ContextUnit] = []
    for record in records:
        units.append(make_context_unit(
            session_id=session_id,
            content=str(record.get("content", "")),
            context_class=str(record.get("context_class", "comment")),
            source_type=cast("str | None", record.get("source_type")),
            metadata=cast("dict[str, str]", record.get("metadata", {})),
        ))
    return units


def intake_runtime_session(repo_root: Path, session_id: str) -> list[ContextUnit]:
    """Build context units from a runtime session: its intent and action outputs."""
    from codetrials.db import RunRepository

    history = RunRepository(repo_root)
    session = history.get_runtime_session(session_id)
    units: list[ContextUnit] = []
    if session is not None:
        units.append(make_context_unit(
            session_id=session_id, content=session.raw_intent,
            context_class="user_prompt", source_type="runtime",
            metadata={"provider": "runtime"},
        ))
    for entry in history.list_runtime_actions(session_id):
        payload = entry.action.proposed_payload_json
        units.append(make_context_unit(
            session_id=session_id, content=payload, context_class="terminal_output",
            source_type=entry.action.action_type, metadata={"provider": "runtime"},
        ))
    return units
