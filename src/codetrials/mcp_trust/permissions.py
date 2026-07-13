"""Source-free MCP permission and data-flow risk analysis."""

from __future__ import annotations

import json
from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, cast

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from codetrials.change.common import hash_obj
from codetrials.mcp_trust.inventory import McpInventoryArtifact, validate_inventory_file
from codetrials.mcp_trust.privacy import assert_mcp_public_artifact

SCHEMA_VERSION = "3.5"

PermissionRiskCategory = Literal[
    "network_access",
    "filesystem_access",
    "shell_access",
    "credential_access",
    "github_write_access",
    "ci_write_access",
    "database_access",
    "customer_data_access",
    "secret_to_network_flow",
    "untrusted_output_to_sensitive_tool",
    "unknown_permission_risk",
]

RiskBucket = Literal["low", "medium", "high", "critical", "unknown"]


class ToolPermissionRiskArtifact(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["3.5"] = SCHEMA_VERSION
    generated_at: str
    label: str
    server_hash: str
    tool_hashes: list[str] = Field(default_factory=list)
    permission_risk_bucket: RiskBucket
    risk_categories: list[PermissionRiskCategory] = Field(default_factory=lambda: [])
    data_flow_categories: list[str] = Field(default_factory=list)
    evidence_bucket: Literal["sufficient", "insufficient"]
    artifact_hash: str
    reason_codes: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_permission_risk(self) -> ToolPermissionRiskArtifact:
        if not self.server_hash:
            raise ValueError("server_hash is required")
        if not self.artifact_hash:
            raise ValueError("artifact_hash is required")
        return self

    def to_public_dict(self) -> dict[str, object]:
        return self.model_dump(mode="json")


def analyze_permissions(path: Path) -> ToolPermissionRiskArtifact:
    return analyze_permission_inventory(validate_inventory_file(path))


def analyze_permission_inventory(inventory: McpInventoryArtifact) -> ToolPermissionRiskArtifact:
    categories = _permission_categories(inventory)
    data_flow_categories = _data_flow_categories(categories)
    risk_bucket = _risk_bucket(categories)
    reason_codes = ["MCP_PERMISSION_RISK_READY"]
    if "secret_to_network_flow" in categories:
        reason_codes.append("MCP_PRIVACY_VIOLATION")
    artifact = ToolPermissionRiskArtifact(
        generated_at=_now(),
        label=inventory.label,
        server_hash=inventory.server_hash,
        tool_hashes=list(inventory.tool_hashes),
        permission_risk_bucket=risk_bucket,
        risk_categories=categories,
        data_flow_categories=data_flow_categories,
        evidence_bucket=(
            "insufficient" if categories == ["unknown_permission_risk"] else "sufficient"
        ),
        artifact_hash="pending",
        reason_codes=reason_codes,
    )
    data = artifact.to_public_dict()
    data["artifact_hash"] = _artifact_hash(data)
    return validate_permission_mapping(cast("Mapping[object, object]", data))


def validate_permission_file(path: Path) -> ToolPermissionRiskArtifact:
    return validate_permission_mapping(_read_mapping(path))


def validate_permission_mapping(payload: Mapping[object, object]) -> ToolPermissionRiskArtifact:
    assert_mcp_public_artifact(dict(payload), source="tool-permission-risk.json")
    try:
        artifact = ToolPermissionRiskArtifact.model_validate(dict(payload))
    except ValidationError as error:
        raise ValueError(f"invalid MCP permission risk: {error}") from error
    if artifact.artifact_hash != _artifact_hash(artifact.to_public_dict()):
        raise ValueError(
            "invalid MCP permission risk: artifact_hash does not match risk content"
        )
    return artifact


def explain_permission(artifact: ToolPermissionRiskArtifact) -> dict[str, object]:
    return {
        "schema_version": SCHEMA_VERSION,
        "risk_state": "valid",
        "label": artifact.label,
        "permission_risk_bucket": artifact.permission_risk_bucket,
        "risk_categories": artifact.risk_categories,
        "data_flow_categories": artifact.data_flow_categories,
        "evidence_bucket": artifact.evidence_bucket,
        "reason_codes": artifact.reason_codes,
    }


def _now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _read_mapping(path: Path) -> Mapping[object, object]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(f"{path}: invalid JSON permission risk: {error}") from error
    if not isinstance(payload, Mapping):
        raise ValueError(f"{path}: permission risk must be a JSON object")
    return cast("Mapping[object, object]", payload)


def _artifact_hash(payload: Mapping[str, object]) -> str:
    data = dict(payload)
    data["artifact_hash"] = ""
    return hash_obj(data)


def _permission_categories(inventory: McpInventoryArtifact) -> list[PermissionRiskCategory]:
    if not inventory.tool_hashes:
        return ["unknown_permission_risk"]
    values = {
        *inventory.tool_categories,
        *inventory.declared_permission_categories,
        *inventory.credential_scope_categories,
    }
    categories: set[PermissionRiskCategory] = set()
    if not values:
        return ["unknown_permission_risk"]
    joined = " ".join(sorted(values))
    if "network" in joined or inventory.transport_category in {"http", "sse", "websocket"}:
        categories.add("network_access")
    if "filesystem" in joined or "file" in joined:
        categories.add("filesystem_access")
    if "shell" in joined or "command" in joined or "execute" in joined:
        categories.add("shell_access")
    if "credential" in joined or "secret" in joined or "token" in joined:
        categories.add("credential_access")
    if "github_write" in joined or "repo_write" in joined or "repository_write" in joined:
        categories.add("github_write_access")
    if "ci_write" in joined or "workflow_write" in joined:
        categories.add("ci_write_access")
    if "database" in joined or "sql" in joined:
        categories.add("database_access")
    if "customer_data" in joined or "pii" in joined:
        categories.add("customer_data_access")
    if (
        "credential_access" in categories or "secrets_adjacent_tool_signal" in values
    ) and "network_access" in categories:
        categories.add("secret_to_network_flow")
    if "untrusted_output_to_command_signal" in values or (
        "shell_access" in categories and "network_access" in categories
    ):
        categories.add("untrusted_output_to_sensitive_tool")
    return sorted(categories)


def _data_flow_categories(categories: list[PermissionRiskCategory]) -> list[str]:
    flows: list[str] = []
    if "secret_to_network_flow" in categories:
        flows.append("secret_to_network")
    if "untrusted_output_to_sensitive_tool" in categories:
        flows.append("untrusted_output_to_sensitive_tool")
    if "customer_data_access" in categories and "network_access" in categories:
        flows.append("customer_data_to_network")
    return flows or ["no_sensitive_flow_signal"]


def _risk_bucket(categories: list[PermissionRiskCategory]) -> RiskBucket:
    if "secret_to_network_flow" in categories:
        return "critical"
    if any(
        category in categories
        for category in (
            "shell_access",
            "credential_access",
            "customer_data_access",
            "database_access",
            "untrusted_output_to_sensitive_tool",
        )
    ):
        return "high"
    if any(
        category in categories
        for category in (
            "network_access",
            "filesystem_access",
            "github_write_access",
            "ci_write_access",
        )
    ):
        return "medium"
    if categories == ["unknown_permission_risk"]:
        return "unknown"
    return "low"
