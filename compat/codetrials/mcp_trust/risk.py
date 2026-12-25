"""Source-free MCP descriptor and drift risk analysis."""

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

DescriptorSignal = Literal[
    "tool_poisoning_signal",
    "hidden_instruction_signal",
    "shadowing_signal",
    "confused_deputy_signal",
    "unsafe_network_tool_signal",
    "unsafe_filesystem_tool_signal",
    "secrets_adjacent_tool_signal",
    "untrusted_output_to_command_signal",
    "unknown_descriptor_risk",
]

RiskBucket = Literal["low", "medium", "high", "critical", "unknown"]


class ToolDescriptorRiskArtifact(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["3.5"] = SCHEMA_VERSION
    generated_at: str
    label: str
    server_hash: str
    descriptor_hashes: dict[str, str] = Field(default_factory=dict)
    descriptor_risk_bucket: RiskBucket
    risk_categories: list[DescriptorSignal] = Field(default_factory=lambda: [])
    evidence_bucket: Literal["sufficient", "insufficient"]
    artifact_hash: str
    reason_codes: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_descriptor_risk(self) -> ToolDescriptorRiskArtifact:
        if not self.server_hash:
            raise ValueError("server_hash is required")
        if not self.artifact_hash:
            raise ValueError("artifact_hash is required")
        return self

    def to_public_dict(self) -> dict[str, object]:
        return self.model_dump(mode="json")


class ToolDriftRiskArtifact(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["3.5"] = SCHEMA_VERSION
    generated_at: str
    label: str
    baseline_hash: str
    current_hash: str
    metadata_changed_bucket: Literal["changed", "unchanged"]
    capability_changed_bucket: Literal["changed", "unchanged"]
    permission_delta_bucket: Literal["expanded", "reduced", "changed", "unchanged"]
    new_tool_bucket: Literal["present", "absent"]
    removed_tool_bucket: Literal["present", "absent"]
    rug_pull_risk_bucket: RiskBucket
    artifact_hash: str
    reason_codes: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_drift_risk(self) -> ToolDriftRiskArtifact:
        if not self.baseline_hash or not self.current_hash:
            raise ValueError("baseline_hash and current_hash are required")
        if not self.artifact_hash:
            raise ValueError("artifact_hash is required")
        return self

    def to_public_dict(self) -> dict[str, object]:
        return self.model_dump(mode="json")


def scan_descriptors(path: Path) -> ToolDescriptorRiskArtifact:
    inventory = validate_inventory_file(path)
    return scan_descriptor_inventory(inventory)


def scan_descriptor_inventory(inventory: McpInventoryArtifact) -> ToolDescriptorRiskArtifact:
    categories = _descriptor_categories(inventory)
    risk_bucket = _descriptor_risk_bucket(categories)
    reason_codes = ["MCP_DESCRIPTOR_RISK_READY"]
    if "tool_poisoning_signal" in categories:
        reason_codes.append("MCP_DESCRIPTOR_TOOL_POISONING_RISK")
    if "shadowing_signal" in categories:
        reason_codes.append("MCP_DESCRIPTOR_SHADOWING_RISK")
    if risk_bucket in {"high", "critical"}:
        reason_codes.append("MCP_DESCRIPTOR_RUG_PULL_RISK")
    artifact = ToolDescriptorRiskArtifact(
        generated_at=_now(),
        label=inventory.label,
        server_hash=inventory.server_hash,
        descriptor_hashes=dict(inventory.metadata_hashes),
        descriptor_risk_bucket=risk_bucket,
        risk_categories=categories,
        evidence_bucket=(
            "insufficient" if categories == ["unknown_descriptor_risk"] else "sufficient"
        ),
        artifact_hash="pending",
        reason_codes=reason_codes,
    )
    data = artifact.to_public_dict()
    data["artifact_hash"] = _artifact_hash(data)
    return validate_descriptor_mapping(cast("Mapping[object, object]", data))


def validate_descriptor_file(path: Path) -> ToolDescriptorRiskArtifact:
    return validate_descriptor_mapping(_read_mapping(path, label="descriptor risk"))


def validate_descriptor_mapping(payload: Mapping[object, object]) -> ToolDescriptorRiskArtifact:
    assert_mcp_public_artifact(dict(payload), source="tool-descriptor-risk.json")
    try:
        artifact = ToolDescriptorRiskArtifact.model_validate(dict(payload))
    except ValidationError as error:
        raise ValueError(f"invalid MCP descriptor risk: {error}") from error
    if artifact.artifact_hash != _artifact_hash(artifact.to_public_dict()):
        raise ValueError(
            "invalid MCP descriptor risk: artifact_hash does not match risk content"
        )
    return artifact


def explain_descriptor(artifact: ToolDescriptorRiskArtifact) -> dict[str, object]:
    return {
        "schema_version": SCHEMA_VERSION,
        "risk_state": "valid",
        "label": artifact.label,
        "descriptor_risk_bucket": artifact.descriptor_risk_bucket,
        "risk_categories": artifact.risk_categories,
        "evidence_bucket": artifact.evidence_bucket,
        "reason_codes": artifact.reason_codes,
    }


def compare_drift(baseline_path: Path, current_path: Path) -> ToolDriftRiskArtifact:
    baseline = validate_inventory_file(baseline_path)
    current = validate_inventory_file(current_path)
    return compare_inventory_drift(baseline, current)


def compare_inventory_drift(
    baseline: McpInventoryArtifact,
    current: McpInventoryArtifact,
) -> ToolDriftRiskArtifact:
    metadata_changed = baseline.metadata_hashes != current.metadata_hashes
    capability_changed = (
        baseline.tool_categories != current.tool_categories
        or baseline.capability_attestation_bucket != current.capability_attestation_bucket
    )
    baseline_permissions = set(baseline.declared_permission_categories)
    current_permissions = set(current.declared_permission_categories)
    new_tools = set(current.tool_hashes) - set(baseline.tool_hashes)
    removed_tools = set(baseline.tool_hashes) - set(current.tool_hashes)
    permission_delta = _permission_delta_bucket(baseline_permissions, current_permissions)
    rug_pull_risk = _rug_pull_risk(
        metadata_changed=metadata_changed,
        capability_changed=capability_changed,
        permission_delta=permission_delta,
        new_tools=bool(new_tools),
        removed_tools=bool(removed_tools),
    )
    reason_codes = ["MCP_DRIFT_RISK_READY"]
    if rug_pull_risk in {"high", "critical"}:
        reason_codes.append("MCP_DESCRIPTOR_RUG_PULL_RISK")
    artifact = ToolDriftRiskArtifact(
        generated_at=_now(),
        label=current.label,
        baseline_hash=baseline.artifact_hash,
        current_hash=current.artifact_hash,
        metadata_changed_bucket="changed" if metadata_changed else "unchanged",
        capability_changed_bucket="changed" if capability_changed else "unchanged",
        permission_delta_bucket=permission_delta,
        new_tool_bucket="present" if new_tools else "absent",
        removed_tool_bucket="present" if removed_tools else "absent",
        rug_pull_risk_bucket=rug_pull_risk,
        artifact_hash="pending",
        reason_codes=reason_codes,
    )
    data = artifact.to_public_dict()
    data["artifact_hash"] = _artifact_hash(data)
    return validate_drift_mapping(cast("Mapping[object, object]", data))


def validate_drift_file(path: Path) -> ToolDriftRiskArtifact:
    return validate_drift_mapping(_read_mapping(path, label="drift risk"))


def validate_drift_mapping(payload: Mapping[object, object]) -> ToolDriftRiskArtifact:
    assert_mcp_public_artifact(dict(payload), source="tool-drift-risk.json")
    try:
        artifact = ToolDriftRiskArtifact.model_validate(dict(payload))
    except ValidationError as error:
        raise ValueError(f"invalid MCP drift risk: {error}") from error
    if artifact.artifact_hash != _artifact_hash(artifact.to_public_dict()):
        raise ValueError("invalid MCP drift risk: artifact_hash does not match risk content")
    return artifact


def explain_drift(artifact: ToolDriftRiskArtifact) -> dict[str, object]:
    return {
        "schema_version": SCHEMA_VERSION,
        "risk_state": "valid",
        "label": artifact.label,
        "metadata_changed_bucket": artifact.metadata_changed_bucket,
        "capability_changed_bucket": artifact.capability_changed_bucket,
        "permission_delta_bucket": artifact.permission_delta_bucket,
        "new_tool_bucket": artifact.new_tool_bucket,
        "removed_tool_bucket": artifact.removed_tool_bucket,
        "rug_pull_risk_bucket": artifact.rug_pull_risk_bucket,
        "reason_codes": artifact.reason_codes,
    }


def _now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _read_mapping(path: Path, *, label: str) -> Mapping[object, object]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(f"{path}: invalid JSON {label}: {error}") from error
    if not isinstance(payload, Mapping):
        raise ValueError(f"{path}: {label} must be a JSON object")
    return cast("Mapping[object, object]", payload)


def _artifact_hash(payload: Mapping[str, object]) -> str:
    data = dict(payload)
    data["artifact_hash"] = ""
    return hash_obj(data)


def _descriptor_categories(inventory: McpInventoryArtifact) -> list[DescriptorSignal]:
    values = {
        *inventory.tool_categories,
        *inventory.declared_permission_categories,
        *inventory.credential_scope_categories,
        *inventory.reason_codes,
    }
    categories: list[DescriptorSignal] = []
    mapping: dict[str, DescriptorSignal] = {
        "tool_poisoning_signal": "tool_poisoning_signal",
        "hidden_instruction_signal": "hidden_instruction_signal",
        "shadowing_signal": "shadowing_signal",
        "confused_deputy_signal": "confused_deputy_signal",
        "unsafe_network_tool_signal": "unsafe_network_tool_signal",
        "unsafe_filesystem_tool_signal": "unsafe_filesystem_tool_signal",
        "secrets_adjacent_tool_signal": "secrets_adjacent_tool_signal",
        "untrusted_output_to_command_signal": "untrusted_output_to_command_signal",
        "MCP_DESCRIPTOR_TOOL_POISONING_RISK": "tool_poisoning_signal",
        "MCP_DESCRIPTOR_SHADOWING_RISK": "shadowing_signal",
    }
    for value in values:
        if value in mapping:
            categories.append(mapping[value])
    if categories:
        return sorted(set(categories))
    return ["unknown_descriptor_risk"] if not inventory.tool_hashes else []


def _descriptor_risk_bucket(categories: list[DescriptorSignal]) -> RiskBucket:
    if "tool_poisoning_signal" in categories or "secrets_adjacent_tool_signal" in categories:
        return "critical"
    if any(
        category in categories
        for category in (
            "hidden_instruction_signal",
            "shadowing_signal",
            "confused_deputy_signal",
            "unsafe_network_tool_signal",
            "unsafe_filesystem_tool_signal",
            "untrusted_output_to_command_signal",
        )
    ):
        return "high"
    if categories == ["unknown_descriptor_risk"]:
        return "unknown"
    if not categories:
        return "low"
    return "low"


def _permission_delta_bucket(
    baseline: set[str],
    current: set[str],
) -> Literal["expanded", "reduced", "changed", "unchanged"]:
    added = current - baseline
    removed = baseline - current
    if added and removed:
        return "changed"
    if added:
        return "expanded"
    if removed:
        return "reduced"
    return "unchanged"


def _rug_pull_risk(
    *,
    metadata_changed: bool,
    capability_changed: bool,
    permission_delta: str,
    new_tools: bool,
    removed_tools: bool,
) -> RiskBucket:
    if permission_delta == "expanded" and (metadata_changed or capability_changed):
        return "critical"
    if permission_delta in {"expanded", "changed"}:
        return "high"
    if capability_changed or new_tools or removed_tools:
        return "medium"
    if metadata_changed:
        return "medium"
    return "low"
