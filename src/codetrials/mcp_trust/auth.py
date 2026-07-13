"""Source-free MCP auth and OAuth posture assessment."""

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

AuthPostureBucket = Literal[
    "auth_required",
    "auth_missing",
    "auth_unknown",
    "auth_optional",
    "auth_misconfigured_signal",
    "not_applicable",
]

OAuthPostureBucket = Literal[
    "oauth_not_present",
    "oauth_present_low_risk",
    "dynamic_client_registration_risk",
    "resource_indicator_missing",
    "redirect_scope_risk",
    "delegated_authorization_risk",
    "oauth_unknown",
]


class McpAuthPostureArtifact(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["3.5"] = SCHEMA_VERSION
    generated_at: str
    label: str
    server_hash: str
    auth_posture_bucket: AuthPostureBucket
    risk_bucket: Literal["low", "medium", "high", "critical", "unknown"]
    evidence_bucket: Literal["sufficient", "insufficient", "not_applicable"]
    artifact_hash: str
    reason_codes: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_posture(self) -> McpAuthPostureArtifact:
        if not self.server_hash:
            raise ValueError("server_hash is required")
        if not self.artifact_hash:
            raise ValueError("artifact_hash is required")
        return self

    def to_public_dict(self) -> dict[str, object]:
        return self.model_dump(mode="json")


class McpOAuthPostureArtifact(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["3.5"] = SCHEMA_VERSION
    generated_at: str
    label: str
    server_hash: str
    oauth_posture_bucket: OAuthPostureBucket
    dynamic_client_registration_bucket: Literal["present", "absent", "unknown"]
    resource_indicator_bucket: Literal["present", "missing", "unknown", "not_applicable"]
    redirect_scope_bucket: Literal["scoped", "broad", "unknown", "not_applicable"]
    delegated_authorization_bucket: Literal["low_risk", "risky", "unknown", "not_applicable"]
    risk_bucket: Literal["low", "medium", "high", "critical", "unknown"]
    evidence_bucket: Literal["sufficient", "insufficient", "not_applicable"]
    artifact_hash: str
    reason_codes: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_posture(self) -> McpOAuthPostureArtifact:
        if not self.server_hash:
            raise ValueError("server_hash is required")
        if not self.artifact_hash:
            raise ValueError("artifact_hash is required")
        return self

    def to_public_dict(self) -> dict[str, object]:
        return self.model_dump(mode="json")


def assess_auth(path: Path) -> McpAuthPostureArtifact:
    inventory = validate_inventory_file(path)
    return assess_auth_inventory(inventory)


def assess_auth_inventory(inventory: McpInventoryArtifact) -> McpAuthPostureArtifact:
    posture = _auth_posture_bucket(inventory)
    reason_codes = ["MCP_AUTH_POSTURE_READY"]
    if posture == "auth_missing":
        reason_codes.append("MCP_AUTH_MISSING")
    if posture == "auth_unknown":
        reason_codes.append("MCP_POLICY_INSUFFICIENT_EVIDENCE")
    artifact = McpAuthPostureArtifact(
        generated_at=_now(),
        label=inventory.label,
        server_hash=inventory.server_hash,
        auth_posture_bucket=posture,
        risk_bucket=_auth_risk(posture, inventory),
        evidence_bucket="insufficient" if posture == "auth_unknown" else "sufficient",
        artifact_hash="pending",
        reason_codes=reason_codes,
    )
    data = artifact.to_public_dict()
    data["artifact_hash"] = _artifact_hash(data)
    return validate_auth_mapping(cast("Mapping[object, object]", data))


def validate_auth_file(path: Path) -> McpAuthPostureArtifact:
    return validate_auth_mapping(_read_mapping(path))


def validate_auth_mapping(payload: Mapping[object, object]) -> McpAuthPostureArtifact:
    assert_mcp_public_artifact(dict(payload), source="mcp-auth-posture.json")
    try:
        artifact = McpAuthPostureArtifact.model_validate(dict(payload))
    except ValidationError as error:
        raise ValueError(f"invalid MCP auth posture: {error}") from error
    if artifact.artifact_hash != _artifact_hash(artifact.to_public_dict()):
        raise ValueError("invalid MCP auth posture: artifact_hash does not match posture content")
    return artifact


def explain_auth(artifact: McpAuthPostureArtifact) -> dict[str, object]:
    return {
        "schema_version": SCHEMA_VERSION,
        "posture_state": "valid",
        "label": artifact.label,
        "auth_posture_bucket": artifact.auth_posture_bucket,
        "risk_bucket": artifact.risk_bucket,
        "evidence_bucket": artifact.evidence_bucket,
        "reason_codes": artifact.reason_codes,
    }


def assess_oauth(path: Path) -> McpOAuthPostureArtifact:
    inventory = validate_inventory_file(path)
    return assess_oauth_inventory(inventory)


def assess_oauth_inventory(inventory: McpInventoryArtifact) -> McpOAuthPostureArtifact:
    categories = _all_categories(inventory)
    posture = _oauth_posture_bucket(inventory, categories)
    reason_codes = ["MCP_OAUTH_POSTURE_READY"]
    if posture == "dynamic_client_registration_risk":
        reason_codes.append("MCP_OAUTH_DCR_RISK")
    if posture == "resource_indicator_missing":
        reason_codes.append("MCP_RESOURCE_INDICATOR_MISSING")
    artifact = McpOAuthPostureArtifact(
        generated_at=_now(),
        label=inventory.label,
        server_hash=inventory.server_hash,
        oauth_posture_bucket=posture,
        dynamic_client_registration_bucket=(
            "present" if "dynamic_client_registration" in categories else "absent"
        ),
        resource_indicator_bucket=_resource_indicator_bucket(posture, categories),
        redirect_scope_bucket=_redirect_scope_bucket(posture, categories),
        delegated_authorization_bucket=_delegated_authorization_bucket(posture, categories),
        risk_bucket=_oauth_risk(posture),
        evidence_bucket="insufficient" if posture == "oauth_unknown" else "sufficient",
        artifact_hash="pending",
        reason_codes=reason_codes,
    )
    data = artifact.to_public_dict()
    data["artifact_hash"] = _artifact_hash(data)
    return validate_oauth_mapping(cast("Mapping[object, object]", data))


def validate_oauth_file(path: Path) -> McpOAuthPostureArtifact:
    return validate_oauth_mapping(_read_mapping(path))


def validate_oauth_mapping(payload: Mapping[object, object]) -> McpOAuthPostureArtifact:
    assert_mcp_public_artifact(dict(payload), source="mcp-oauth-posture.json")
    try:
        artifact = McpOAuthPostureArtifact.model_validate(dict(payload))
    except ValidationError as error:
        raise ValueError(f"invalid MCP OAuth posture: {error}") from error
    if artifact.artifact_hash != _artifact_hash(artifact.to_public_dict()):
        raise ValueError("invalid MCP OAuth posture: artifact_hash does not match posture content")
    return artifact


def explain_oauth(artifact: McpOAuthPostureArtifact) -> dict[str, object]:
    return {
        "schema_version": SCHEMA_VERSION,
        "posture_state": "valid",
        "label": artifact.label,
        "oauth_posture_bucket": artifact.oauth_posture_bucket,
        "dynamic_client_registration_bucket": artifact.dynamic_client_registration_bucket,
        "resource_indicator_bucket": artifact.resource_indicator_bucket,
        "redirect_scope_bucket": artifact.redirect_scope_bucket,
        "delegated_authorization_bucket": artifact.delegated_authorization_bucket,
        "risk_bucket": artifact.risk_bucket,
        "evidence_bucket": artifact.evidence_bucket,
        "reason_codes": artifact.reason_codes,
    }


def _read_mapping(path: Path) -> Mapping[object, object]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(f"{path}: invalid JSON posture: {error}") from error
    if not isinstance(payload, Mapping):
        raise ValueError(f"{path}: posture must be a JSON object")
    return cast("Mapping[object, object]", payload)


def _now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _artifact_hash(payload: Mapping[str, object]) -> str:
    data = dict(payload)
    data["artifact_hash"] = ""
    return hash_obj(data)


def _auth_posture_bucket(inventory: McpInventoryArtifact) -> AuthPostureBucket:
    declared = inventory.auth_declared_bucket
    categories = _all_categories(inventory)
    if "auth_misconfigured_signal" in categories:
        return "auth_misconfigured_signal"
    if inventory.transport_category in {"stdio", "local"} and declared == "auth_not_declared":
        return "not_applicable"
    if declared in {"auth_required", "oauth_required", "required", "oauth"}:
        return "auth_required"
    if declared in {"auth_optional", "optional"}:
        return "auth_optional"
    if declared in {"auth_not_declared", "none", "public"}:
        return "auth_missing" if _remote_like(inventory) else "not_applicable"
    return "auth_unknown"


def _auth_risk(
    posture: AuthPostureBucket,
    inventory: McpInventoryArtifact,
) -> Literal["low", "medium", "high", "critical", "unknown"]:
    if posture == "auth_missing" and _remote_like(inventory):
        return "high"
    if posture == "auth_misconfigured_signal":
        return "high"
    if posture == "auth_optional":
        return "medium"
    if posture == "auth_unknown":
        return "unknown"
    return "low"


def _remote_like(inventory: McpInventoryArtifact) -> bool:
    return inventory.transport_category in {"http", "sse", "websocket", "remote"}


def _all_categories(inventory: McpInventoryArtifact) -> set[str]:
    return {
        *inventory.tool_categories,
        *inventory.declared_permission_categories,
        *inventory.credential_scope_categories,
        *inventory.reason_codes,
        inventory.auth_declared_bucket,
        inventory.capability_attestation_bucket,
    }


def _oauth_posture_bucket(
    inventory: McpInventoryArtifact,
    categories: set[str],
) -> OAuthPostureBucket:
    if "dynamic_client_registration" in categories:
        return "dynamic_client_registration_risk"
    if "resource_indicator_missing" in categories:
        return "resource_indicator_missing"
    if "redirect_scope_risk" in categories or "redirect_broad" in categories:
        return "redirect_scope_risk"
    if "delegated_authorization_risk" in categories:
        return "delegated_authorization_risk"
    if _oauth_present(inventory, categories):
        return "oauth_present_low_risk"
    if inventory.auth_declared_bucket == "auth_unknown":
        return "oauth_unknown"
    return "oauth_not_present"


def _oauth_present(inventory: McpInventoryArtifact, categories: set[str]) -> bool:
    if inventory.auth_declared_bucket in {"oauth", "oauth_required"}:
        return True
    return any(category.startswith("oauth") for category in categories)


def _resource_indicator_bucket(
    posture: OAuthPostureBucket,
    categories: set[str],
) -> Literal["present", "missing", "unknown", "not_applicable"]:
    if posture == "oauth_not_present":
        return "not_applicable"
    if "resource_indicator_missing" in categories:
        return "missing"
    if "resource_indicator_present" in categories:
        return "present"
    return "unknown"


def _redirect_scope_bucket(
    posture: OAuthPostureBucket,
    categories: set[str],
) -> Literal["scoped", "broad", "unknown", "not_applicable"]:
    if posture == "oauth_not_present":
        return "not_applicable"
    if "redirect_scope_risk" in categories or "redirect_broad" in categories:
        return "broad"
    if "redirect_scoped" in categories:
        return "scoped"
    return "unknown"


def _delegated_authorization_bucket(
    posture: OAuthPostureBucket,
    categories: set[str],
) -> Literal["low_risk", "risky", "unknown", "not_applicable"]:
    if posture == "oauth_not_present":
        return "not_applicable"
    if "delegated_authorization_risk" in categories:
        return "risky"
    if "delegated_authorization_low_risk" in categories:
        return "low_risk"
    return "unknown"


def _oauth_risk(
    posture: OAuthPostureBucket,
) -> Literal["low", "medium", "high", "critical", "unknown"]:
    if posture in {
        "dynamic_client_registration_risk",
        "resource_indicator_missing",
        "redirect_scope_risk",
    }:
        return "high"
    if posture == "delegated_authorization_risk":
        return "medium"
    if posture == "oauth_unknown":
        return "unknown"
    return "low"
