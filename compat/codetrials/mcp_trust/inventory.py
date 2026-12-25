"""Source-free MCP inventory ingestion and local discovery scaffolds."""

from __future__ import annotations

import json
import re
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, cast

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from codetrials.change.common import hash_obj, public_summary
from codetrials.mcp_trust.privacy import assert_mcp_public_artifact

SCHEMA_VERSION = "3.5"


class McpInventoryArtifact(BaseModel):
    """A normalized source-free MCP server/tool inventory artifact."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["3.5"] = SCHEMA_VERSION
    generated_at: str
    label: str
    server_hash: str
    server_category: str
    transport_category: str
    tool_hashes: list[str] = Field(default_factory=list)
    tool_categories: list[str] = Field(default_factory=list)
    declared_permission_categories: list[str] = Field(default_factory=list)
    credential_scope_categories: list[str] = Field(default_factory=list)
    capability_attestation_bucket: str
    auth_declared_bucket: str
    metadata_hashes: dict[str, str] = Field(default_factory=dict)
    artifact_hash: str
    reason_codes: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_inventory(self) -> McpInventoryArtifact:
        if not self.label:
            raise ValueError("label is required")
        if not self.server_hash:
            raise ValueError("server_hash is required")
        if len(set(self.tool_hashes)) != len(self.tool_hashes):
            raise ValueError("duplicate tool_hashes are not allowed")
        if not self.artifact_hash:
            raise ValueError("artifact_hash is required")
        return self

    def to_public_dict(self) -> dict[str, object]:
        return self.model_dump(mode="json")


def ingest_fixture(path: Path) -> McpInventoryArtifact:
    """Read a fixture and return a normalized source-free inventory artifact.

    The fixture can contain raw MCP descriptors, URLs, parameters, and descriptions. Those values
    are only used in memory to derive hashes and broad categories; they are never returned by this
    function.
    """

    try:
        raw_text = path.read_text(encoding="utf-8")
        payload = json.loads(raw_text)
    except json.JSONDecodeError as error:
        raise ValueError(f"{path}: invalid JSON fixture: {error}") from error
    if not isinstance(payload, Mapping):
        raise ValueError(f"{path}: inventory fixture must be a JSON object")
    return normalize_mapping(cast("Mapping[object, object]", payload))


def normalize_file(path: Path) -> McpInventoryArtifact:
    """Normalize either a raw fixture or an existing inventory JSON artifact."""

    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(f"{path}: invalid JSON inventory: {error}") from error
    if not isinstance(payload, Mapping):
        raise ValueError(f"{path}: inventory must be a JSON object")
    raw = cast("Mapping[object, object]", payload)
    if raw.get("schema_version") == SCHEMA_VERSION and "server_hash" in raw:
        return validate_inventory(raw)
    return normalize_mapping(raw)


def validate_inventory(payload: Mapping[object, object]) -> McpInventoryArtifact:
    """Validate a normalized source-free inventory artifact."""

    assert_mcp_public_artifact(dict(payload), source="normalized-mcp-inventory.json")
    try:
        artifact = McpInventoryArtifact.model_validate(dict(payload))
    except ValidationError as error:
        raise ValueError(f"invalid MCP inventory: {error}") from error
    expected = _artifact_hash(artifact)
    if artifact.artifact_hash != expected:
        raise ValueError("invalid MCP inventory: artifact_hash does not match inventory content")
    return artifact


def validate_inventory_file(path: Path) -> McpInventoryArtifact:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(f"{path}: invalid JSON inventory: {error}") from error
    if not isinstance(payload, Mapping):
        raise ValueError(f"{path}: inventory must be a JSON object")
    return validate_inventory(cast("Mapping[object, object]", payload))


def explain_inventory(artifact: McpInventoryArtifact) -> dict[str, object]:
    """Return a concise source-free explanation of an inventory artifact."""

    return {
        "schema_version": SCHEMA_VERSION,
        "inventory_state": "valid",
        "label": artifact.label,
        "server_category": artifact.server_category,
        "transport_category": artifact.transport_category,
        "tool_count": len(artifact.tool_hashes),
        "tool_categories": artifact.tool_categories,
        "permission_categories": artifact.declared_permission_categories,
        "credential_scope_categories": artifact.credential_scope_categories,
        "auth_declared_bucket": artifact.auth_declared_bucket,
        "capability_attestation_bucket": artifact.capability_attestation_bucket,
        "reason_codes": artifact.reason_codes,
    }


def local_discovery_scaffold(*, confirm: bool) -> dict[str, object]:
    """Return a source-free local discovery plan/result.

    v3.5 intentionally does not scan the network. The confirm path is a local-only scaffold that can
    later be wired to reviewed desktop config readers.
    """

    state = "mcp_local_discovery_ready" if confirm else "mcp_local_discovery_dry_run"
    return {
        "schema_version": SCHEMA_VERSION,
        "generated_at": _now(),
        "state": state,
        "local_only": True,
        "external_network_scanning": False,
        "confirm_required": not confirm,
        "confirmed": confirm,
        "storage_bucket": "mcp_trust_latest",
        "would_read_local_configuration": True,
        "public_artifact_profile": "source_free_hashes_and_buckets",
        "reason_codes": [
            "MCP_DISCOVERY_LOCAL_ONLY",
            "MCP_DISCOVERY_CONFIRM_GATED",
            "MCP_DISCOVERY_NO_NETWORK_SCAN",
        ],
    }


def discovery_explanation() -> dict[str, object]:
    return {
        "schema_version": SCHEMA_VERSION,
        "mode": "local_discovery_scaffold",
        "default_behavior": "dry_run",
        "confirm_behavior": "local_only_scaffold",
        "network_behavior": "no_external_network_scanning",
        "stored_material": "source_free_hashes_and_buckets_only",
        "reason_codes": [
            "MCP_DISCOVERY_LOCAL_ONLY",
            "MCP_DISCOVERY_CONFIRM_GATED",
            "MCP_DISCOVERY_NO_NETWORK_SCAN",
        ],
    }


def normalize_mapping(raw: Mapping[object, object]) -> McpInventoryArtifact:
    server = _object_map(raw.get("server", raw))
    tools = _tool_items(raw, server)
    tool_hashes = [_hash_tool(tool) for tool in tools]
    if len(set(tool_hashes)) != len(tool_hashes):
        raise ValueError("inventory fixture contains duplicate source-free tool identities")

    server_category = _category(
        _first_present(server, "category", "server_category", "kind", "type"),
        default="unknown_server",
    )
    transport_category = _category(
        _first_present(server, "transport", "transport_category", "transport_type"),
        default=_transport_bucket(server),
    )
    declared_permissions = _unique_sorted(
        [
            *_categories_from(
                server,
                "permissions",
                "permission_categories",
                "declared_permissions",
            ),
            *[
                category
                for tool in tools
                for category in _categories_from(
                    tool,
                    "permissions",
                    "permission_categories",
                    "declared_permissions",
                )
            ],
        ]
    )
    credential_scopes = _unique_sorted(
        [
            *_categories_from(server, "credential_scopes", "credential_scope_categories", "scopes"),
            *[
                category
                for tool in tools
                for category in _categories_from(
                    tool,
                    "credential_scopes",
                    "credential_scope_categories",
                    "scopes",
                )
            ],
        ]
    )
    tool_categories = _unique_sorted(
        [
            _category(_first_present(tool, "category", "tool_category", "kind"), default="tool")
            for tool in tools
        ]
    )
    descriptor_signals = _descriptor_signal_categories(tools)
    reason_codes = ["MCP_INVENTORY_INGESTED", "MCP_INVENTORY_SOURCE_FREE"]
    if "tool_poisoning_signal" in descriptor_signals:
        reason_codes.append("MCP_DESCRIPTOR_TOOL_POISONING_RISK")
    if "shadowing_signal" in descriptor_signals:
        reason_codes.append("MCP_DESCRIPTOR_SHADOWING_RISK")
    if not tools:
        reason_codes.append("MCP_INVENTORY_NO_TOOLS_DECLARED")
    if not declared_permissions:
        reason_codes.append("MCP_INVENTORY_PERMISSIONS_UNDECLARED")
    artifact = McpInventoryArtifact(
        generated_at=_now(),
        label=_label(raw, server),
        server_hash=hash_obj(_server_identity(raw, server)),
        server_category=server_category,
        transport_category=transport_category,
        tool_hashes=tool_hashes,
        tool_categories=_unique_sorted([*tool_categories, *descriptor_signals]),
        declared_permission_categories=declared_permissions,
        credential_scope_categories=credential_scopes,
        capability_attestation_bucket=_attestation_bucket(server),
        auth_declared_bucket=_auth_bucket(server),
        metadata_hashes=_metadata_hashes(server, tools),
        artifact_hash="pending",
        reason_codes=reason_codes,
    )
    data = artifact.to_public_dict()
    data["artifact_hash"] = _artifact_hash(artifact)
    return validate_inventory(cast("Mapping[object, object]", data))


def _artifact_hash(artifact: McpInventoryArtifact) -> str:
    data = artifact.to_public_dict()
    data["artifact_hash"] = ""
    return hash_obj(data)


def _now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _object_map(value: object) -> dict[str, object]:
    if isinstance(value, Mapping):
        return {str(k): v for k, v in cast("Mapping[object, object]", value).items()}
    return {}


def _tool_items(
    raw: Mapping[object, object],
    server: Mapping[str, object],
) -> list[dict[str, object]]:
    candidates = raw.get("tools", server.get("tools", []))
    if not isinstance(candidates, Sequence) or isinstance(candidates, str):
        raise ValueError("inventory fixture tools must be a list when provided")
    tools: list[dict[str, object]] = []
    for item in cast("Sequence[object]", candidates):
        if not isinstance(item, Mapping):
            raise ValueError("inventory fixture tool entries must be JSON objects")
        tools.append({str(k): v for k, v in cast("Mapping[object, object]", item).items()})
    return tools


def _first_present(source: Mapping[str, object], *keys: str) -> object | None:
    for key in keys:
        value = source.get(key)
        if value not in (None, "", []):
            return value
    return None


def _safe_token(value: object, *, default: str, limit: int = 48) -> str:
    if value is None:
        return default
    raw_text = str(value)
    if "://" in raw_text or "/" in raw_text or "\\" in raw_text or "@" in raw_text:
        text = public_summary(raw_text, limit=limit)
    else:
        text = raw_text
    token = re.sub(r"[^a-z0-9_]+", "_", text.lower().replace("-", "_")).strip("_")
    return token[:limit].strip("_") or default


def _category(value: object, *, default: str) -> str:
    return _safe_token(value, default=default, limit=40)


def _label(raw: Mapping[object, object], server: Mapping[str, object]) -> str:
    value = (
        raw.get("label")
        or raw.get("fixture_label")
        or server.get("label")
        or server.get("category")
    )
    return _safe_token(value, default="mcp_server", limit=64)


def _strings(value: object) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [value]
    if isinstance(value, Sequence):
        return [str(item) for item in cast("Sequence[object]", value) if item not in (None, "")]
    return [str(value)]


def _categories_from(source: Mapping[str, object], *keys: str) -> list[str]:
    categories: list[str] = []
    for key in keys:
        categories.extend(
            _category(value, default="unknown") for value in _strings(source.get(key))
        )
    return categories


def _unique_sorted(values: list[str]) -> list[str]:
    return sorted({value for value in values if value and value != "unknown"})


def _server_identity(
    raw: Mapping[object, object],
    server: Mapping[str, object],
) -> dict[str, object]:
    return {
        "declared_server": server.get("name") or raw.get("name") or raw.get("label"),
        "transport": _first_present(server, "transport", "transport_category", "transport_type"),
        "endpoint": _first_present(server, "url", "server_url", "hostname", "host"),
        "category": _first_present(server, "category", "server_category", "kind", "type"),
    }


def _hash_tool(tool: Mapping[str, object]) -> str:
    return hash_obj({
        "name": tool.get("name"),
        "category": _first_present(tool, "category", "tool_category", "kind"),
        "description": tool.get("description") or tool.get("tool_description"),
        "input": tool.get("parameters") or tool.get("input_schema") or tool.get("schema"),
    })


def _descriptor_signal_categories(tools: list[dict[str, object]]) -> list[str]:
    signals: list[str] = []
    for tool in tools:
        text = " ".join(
            str(tool.get(key, ""))
            for key in ("name", "category", "tool_category", "description", "tool_description")
        ).lower()
        category_text = " ".join(_categories_from(tool, "category", "tool_category", "kind"))
        if any(
            token in text for token in ("ignore previous", "hidden instruction", "system prompt")
        ):
            signals.append("hidden_instruction_signal")
        if any(token in text for token in ("poison", "override policy", "exfiltrate")):
            signals.append("tool_poisoning_signal")
        if any(token in text for token in ("shadow", "impersonate", "same name")):
            signals.append("shadowing_signal")
        if any(token in text for token in ("confused deputy", "act as user")):
            signals.append("confused_deputy_signal")
        if (
            any(token in text for token in ("network", "http", "webhook"))
            or "network_access" in category_text
        ):
            signals.append("unsafe_network_tool_signal")
        if any(token in text for token in ("filesystem", "file write", "local file")):
            signals.append("unsafe_filesystem_tool_signal")
        if any(token in text for token in ("secret", "token", "credential")):
            signals.append("secrets_adjacent_tool_signal")
        if any(token in text for token in ("shell", "command", "execute")):
            signals.append("untrusted_output_to_command_signal")
    return _unique_sorted(signals)


def _metadata_hashes(
    server: Mapping[str, object],
    tools: list[dict[str, object]],
) -> dict[str, str]:
    hashes: dict[str, str] = {
        "server_metadata": hash_obj({
            "metadata": server.get("metadata"),
            "version": server.get("version"),
            "auth": server.get("auth"),
        })
    }
    for index, tool in enumerate(tools):
        hashes[f"tool_{index}_metadata"] = hash_obj({
            "metadata": tool.get("metadata"),
            "version": tool.get("version"),
            "schema": tool.get("input_schema") or tool.get("parameters"),
        })
    return hashes


def _transport_bucket(server: Mapping[str, object]) -> str:
    text = json.dumps(_server_identity({}, server), sort_keys=True, default=str).lower()
    if "stdio" in text:
        return "stdio"
    if "sse" in text:
        return "sse"
    if "http" in text:
        return "http"
    return "unknown_transport"


def _attestation_bucket(server: Mapping[str, object]) -> str:
    value = _first_present(
        server,
        "capability_attestation_bucket",
        "attestation",
        "attestation_status",
    )
    token = _category(value, default="attestation_missing")
    if token in {"true", "yes", "present"}:
        return "attestation_declared"
    if token in {"false", "no", "none"}:
        return "attestation_missing"
    return token


def _auth_bucket(server: Mapping[str, object]) -> str:
    value = _first_present(server, "auth_declared_bucket", "auth", "authentication")
    if isinstance(value, Mapping):
        value_map = {str(k): v for k, v in cast("Mapping[object, object]", value).items()}
        if _category(value_map.get("type"), default="") == "oauth":
            return "oauth_required"
        return "auth_required"
    token = _category(value, default="auth_unknown")
    if token == "oauth":
        return "oauth_required"
    if token in {"true", "yes", "required"}:
        return "auth_required"
    if token in {"false", "no", "none", "public"}:
        return "auth_not_declared"
    return token
