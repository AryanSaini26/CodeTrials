"""Source-free MCP-BOM build, validation, and explanation."""

from __future__ import annotations

import json
from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, cast

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from codetrials.change.common import hash_obj
from codetrials.mcp_trust.privacy import assert_mcp_public_artifact
from codetrials.mcp_trust.store import load_latest

SCHEMA_VERSION = "3.5"

SOURCE_FILES: dict[str, str] = {
    "inventory": "normalized-mcp-inventory.json",
    "inventory_fallback": "mcp-inventory.json",
    "auth": "mcp-auth-posture.json",
    "oauth": "mcp-oauth-posture.json",
    "descriptor": "tool-descriptor-risk.json",
    "drift": "tool-drift-risk.json",
    "permission": "tool-permission-risk.json",
    "attestation": "capability-attestation.json",
    "policy_decision": "mcp-policy-decision.json",
}


class McpBomArtifact(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["3.5"] = SCHEMA_VERSION
    generated_at: str
    label: str
    bom_status: Literal["complete", "partial", "invalid"]
    inventory_hash: str | None = None
    server_hashes: list[str] = Field(default_factory=list)
    tool_hashes: list[str] = Field(default_factory=list)
    tool_categories: list[str] = Field(default_factory=list)
    permission_categories: list[str] = Field(default_factory=list)
    auth_posture_hash: str | None = None
    oauth_posture_hash: str | None = None
    descriptor_risk_hash: str | None = None
    drift_risk_hash: str | None = None
    attestation_status_hash: str | None = None
    policy_decision_hash: str | None = None
    artifact_hashes: dict[str, str] = Field(default_factory=dict)
    missing_artifacts: list[str] = Field(default_factory=list)
    malformed_artifacts: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    reason_codes: list[str] = Field(default_factory=list)
    artifact_hash: str

    @model_validator(mode="after")
    def validate_bom(self) -> McpBomArtifact:
        if not self.artifact_hash:
            raise ValueError("artifact_hash is required")
        if self.bom_status == "complete" and (self.missing_artifacts or self.malformed_artifacts):
            raise ValueError("complete MCP-BOM cannot include missing or malformed artifacts")
        return self

    def to_public_dict(self) -> dict[str, object]:
        return self.model_dump(mode="json")


def build_bom(repo_root: Path) -> McpBomArtifact:
    loaded, missing, malformed = _load_sources(repo_root)
    inventory = _mapping(loaded.get("inventory") or loaded.get("inventory_fallback"))
    auth = _mapping(loaded.get("auth"))
    oauth = _mapping(loaded.get("oauth"))
    descriptor = _mapping(loaded.get("descriptor"))
    drift = _mapping(loaded.get("drift"))
    permission = _mapping(loaded.get("permission"))
    attestation = _mapping(loaded.get("attestation"))
    policy_decision = _mapping(loaded.get("policy_decision"))

    if not inventory:
        missing = sorted(set([*missing, "inventory"]))

    artifact_hashes: dict[str, str] = {}
    for key, value in loaded.items():
        mapped = _mapping(value)
        artifact_hash = _artifact_hash_from_mapping(mapped)
        if artifact_hash is not None:
            artifact_hashes[key] = artifact_hash
    reason_codes = ["MCP_BOM_BUILT"]
    if missing:
        reason_codes.append("MCP_BOM_PARTIAL")
    if malformed:
        reason_codes.append("MCP_BOM_MALFORMED_INPUT")

    artifact = McpBomArtifact(
        generated_at=_now(),
        label=_label(inventory, auth, oauth, descriptor, permission, policy_decision),
        bom_status="invalid" if malformed else ("partial" if missing else "complete"),
        inventory_hash=_string(inventory, "artifact_hash"),
        server_hashes=_server_hashes(inventory, auth, oauth, descriptor, permission),
        tool_hashes=_list(inventory, "tool_hashes"),
        tool_categories=_list(inventory, "tool_categories"),
        permission_categories=_permission_categories(inventory, permission),
        auth_posture_hash=_artifact_hash_from_mapping(auth),
        oauth_posture_hash=_artifact_hash_from_mapping(oauth),
        descriptor_risk_hash=_artifact_hash_from_mapping(descriptor),
        drift_risk_hash=_artifact_hash_from_mapping(drift),
        attestation_status_hash=_attestation_status_hash(attestation),
        policy_decision_hash=_artifact_hash_from_mapping(policy_decision),
        artifact_hashes=artifact_hashes,
        missing_artifacts=missing,
        malformed_artifacts=malformed,
        limitations=[
            "mcp_bom_contains_hashes_categories_status_buckets_and_reason_codes_only",
            "mcp_bom_does_not_include_raw_mcp_descriptors_parameters_calls_or_outputs",
        ],
        reason_codes=reason_codes,
        artifact_hash="pending",
    )
    data = artifact.to_public_dict()
    data["artifact_hash"] = _artifact_hash(data)
    return validate_bom_mapping(cast("Mapping[object, object]", data))


def validate_bom_file(path: Path) -> McpBomArtifact:
    return validate_bom_mapping(_read_mapping(path))


def validate_bom_mapping(payload: Mapping[object, object]) -> McpBomArtifact:
    assert_mcp_public_artifact(dict(payload), source="mcp-bom.json")
    try:
        artifact = McpBomArtifact.model_validate(dict(payload))
    except ValidationError as error:
        raise ValueError(f"invalid MCP-BOM: {error}") from error
    if artifact.artifact_hash != _artifact_hash(artifact.to_public_dict()):
        raise ValueError("invalid MCP-BOM: artifact_hash does not match content")
    return artifact


def explain_bom(artifact: McpBomArtifact) -> dict[str, object]:
    return {
        "schema_version": SCHEMA_VERSION,
        "bom_state": "valid",
        "label": artifact.label,
        "bom_status": artifact.bom_status,
        "tool_count": len(artifact.tool_hashes),
        "tool_categories": artifact.tool_categories,
        "permission_categories": artifact.permission_categories,
        "missing_artifacts": artifact.missing_artifacts,
        "malformed_artifacts": artifact.malformed_artifacts,
        "reason_codes": artifact.reason_codes,
        "limitations": artifact.limitations,
    }


def _load_sources(repo_root: Path) -> tuple[dict[str, object], list[str], list[str]]:
    loaded: dict[str, object] = {}
    missing: list[str] = []
    malformed: list[str] = []
    for key, name in SOURCE_FILES.items():
        payload = load_latest(repo_root, name)
        if payload is None:
            if key != "inventory_fallback":
                missing.append(key)
            continue
        if not isinstance(payload, Mapping):
            malformed.append(key)
            continue
        try:
            mapped_payload = {
                str(item_key): item_value
                for item_key, item_value in cast("Mapping[object, object]", payload).items()
            }
            assert_mcp_public_artifact(mapped_payload, source=name)
        except ValueError:
            malformed.append(key)
            continue
        loaded[key] = mapped_payload
    if "inventory" in loaded:
        missing = [item for item in missing if item != "inventory_fallback"]
    elif "inventory_fallback" in loaded:
        missing = [item for item in missing if item != "inventory"]
    return loaded, sorted(set(missing)), sorted(set(malformed))


def _mapping(payload: object | None) -> Mapping[str, object] | None:
    if isinstance(payload, Mapping):
        return {str(k): v for k, v in cast("Mapping[object, object]", payload).items()}
    return None


def _label(*items: Mapping[str, object] | None) -> str:
    for item in items:
        if item is not None and isinstance(item.get("label"), str):
            return cast("str", item["label"])
    return "mcp_trust"


def _server_hashes(*items: Mapping[str, object] | None) -> list[str]:
    hashes: set[str] = set()
    for item in items:
        value = _string(item, "server_hash")
        if value:
            hashes.add(value)
    return sorted(hashes)


def _permission_categories(
    inventory: Mapping[str, object] | None,
    permission: Mapping[str, object] | None,
) -> list[str]:
    values = [
        *_list(inventory, "declared_permission_categories"),
        *_list(inventory, "credential_scope_categories"),
        *_list(permission, "risk_categories"),
        *_list(permission, "data_flow_categories"),
    ]
    return sorted(set(values))


def _list(item: Mapping[str, object] | None, key: str) -> list[str]:
    if item is None:
        return []
    value = item.get(key)
    if not isinstance(value, list):
        return []
    return sorted({str(element) for element in cast("list[object]", value)})


def _string(item: Mapping[str, object] | None, key: str) -> str | None:
    if item is None:
        return None
    value = item.get(key)
    return str(value) if isinstance(value, str) and value else None


def _artifact_hash_from_mapping(item: Mapping[str, object] | None) -> str | None:
    if item is None:
        return None
    value = _string(item, "artifact_hash")
    return value or hash_obj(dict(item))


def _attestation_status_hash(attestation: Mapping[str, object] | None) -> str | None:
    if attestation is None:
        return None
    return hash_obj({
        "attestation_status_bucket": attestation.get("attestation_status_bucket"),
        "signature_status_bucket": attestation.get("signature_status_bucket"),
        "freshness_bucket": attestation.get("freshness_bucket"),
    })


def _read_mapping(path: Path) -> Mapping[object, object]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(f"{path}: invalid JSON MCP-BOM: {error}") from error
    if not isinstance(payload, Mapping):
        raise ValueError(f"{path}: MCP-BOM must be a JSON object")
    return cast("Mapping[object, object]", payload)


def _now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _artifact_hash(payload: Mapping[str, object]) -> str:
    data = dict(payload)
    data["artifact_hash"] = ""
    return hash_obj(data)
