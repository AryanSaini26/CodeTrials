"""Source-free MCP trust policy template, validation, and evaluation."""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, cast

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from codetrials.change.common import hash_obj
from codetrials.mcp_trust.attestation import (
    CapabilityAttestationArtifact,
    validate_attestation_mapping,
    verify_attestation,
)
from codetrials.mcp_trust.auth import (
    McpAuthPostureArtifact,
    McpOAuthPostureArtifact,
    validate_auth_mapping,
    validate_oauth_mapping,
)
from codetrials.mcp_trust.inventory import McpInventoryArtifact, validate_inventory
from codetrials.mcp_trust.permissions import (
    ToolPermissionRiskArtifact,
    validate_permission_mapping,
)
from codetrials.mcp_trust.privacy import assert_mcp_public_artifact
from codetrials.mcp_trust.risk import (
    ToolDescriptorRiskArtifact,
    ToolDriftRiskArtifact,
    validate_descriptor_mapping,
    validate_drift_mapping,
)
from codetrials.mcp_trust.store import load_latest

SCHEMA_VERSION = "3.5"

PolicyDecision = Literal[
    "mcp_trusted",
    "mcp_warn",
    "mcp_requires_approval",
    "mcp_block",
    "mcp_insufficient_evidence",
    "mcp_invalid",
]
RiskBucket = Literal["low", "medium", "high", "critical", "unknown"]

REQUIRED_EVIDENCE: tuple[str, ...] = (
    "inventory",
    "auth",
    "oauth",
    "descriptor",
    "permission",
    "attestation",
)


class McpTrustPolicy(BaseModel):
    """Editable source-free trust policy.

    The policy references only normalized buckets/categories emitted by earlier MCP Trust phases.
    It never contains raw MCP descriptor, server, prompt, call, or output content.
    """

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["3.5"] = SCHEMA_VERSION
    name: str = "default_mcp_trust_policy"
    default_decision: Literal["mcp_warn", "mcp_requires_approval"] = "mcp_warn"
    block_on: list[str] = Field(default_factory=list)
    require_approval_on: list[str] = Field(default_factory=list)
    required_evidence: list[str] = Field(default_factory=lambda: list(REQUIRED_EVIDENCE))
    trusted_requirements: dict[str, object] = Field(default_factory=dict)
    limitations: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_policy(self) -> McpTrustPolicy:
        valid_evidence = {*REQUIRED_EVIDENCE, "drift"}
        unknown = sorted(set(self.required_evidence) - valid_evidence)
        if unknown:
            raise ValueError(f"unknown required evidence: {', '.join(unknown)}")
        if self.default_decision == "mcp_requires_approval" and not self.require_approval_on:
            raise ValueError(
                "require_approval_on must be set when default_decision requires approval"
            )
        return self

    def to_public_dict(self) -> dict[str, object]:
        return self.model_dump(mode="json")


class McpPolicyDecisionArtifact(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["3.5"] = SCHEMA_VERSION
    generated_at: str
    label: str
    policy_name: str
    policy_decision: PolicyDecision
    risk_bucket: RiskBucket
    evidence_bucket: Literal["sufficient", "insufficient", "invalid"]
    artifact_hash: str
    input_hashes: dict[str, str] = Field(default_factory=dict)
    missing_evidence: list[str] = Field(default_factory=list)
    reason_codes: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_decision(self) -> McpPolicyDecisionArtifact:
        if not self.artifact_hash:
            raise ValueError("artifact_hash is required")
        if self.evidence_bucket == "sufficient" and self.missing_evidence:
            raise ValueError("sufficient evidence cannot include missing_evidence")
        return self

    def to_public_dict(self) -> dict[str, object]:
        return self.model_dump(mode="json")


def default_policy() -> McpTrustPolicy:
    return McpTrustPolicy(
        block_on=[
            "auth_missing_remote",
            "descriptor_poisoning",
            "critical_permission_flow",
        ],
        require_approval_on=[
            "oauth_dcr_network",
            "drift_permission_expansion",
            "high_permission_risk",
            "missing_or_stale_attestation",
        ],
        trusted_requirements={
            "auth_posture": "auth_required",
            "max_risk_bucket": "low",
            "attestation": "verified_fresh",
        },
        limitations=[
            "source_free_policy_decisions_use_hashes_categories_and_risk_buckets",
            "configured_mcp_servers_are_not_sandboxed_by_this_artifact",
        ],
    )


def render_policy(policy: McpTrustPolicy | None = None) -> str:
    payload = (policy or default_policy()).to_public_dict()
    assert_mcp_public_artifact(payload, source="mcp-trust-policy.yaml")
    return yaml.safe_dump(payload, sort_keys=False)


def load_policy_file(path: Path) -> McpTrustPolicy:
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as error:
        raise ValueError(f"{path}: invalid MCP trust policy YAML: {error}") from error
    if not isinstance(raw, Mapping):
        raise ValueError(f"{path}: MCP trust policy must be a YAML object")
    return validate_policy_mapping(cast("Mapping[object, object]", raw))


def validate_policy_mapping(payload: Mapping[object, object]) -> McpTrustPolicy:
    assert_mcp_public_artifact(dict(payload), source="mcp-trust-policy.yaml")
    try:
        return McpTrustPolicy.model_validate(dict(payload))
    except ValidationError as error:
        raise ValueError(f"invalid MCP trust policy: {error}") from error


def evaluate_policy(
    repo_root: Path,
    *,
    policy: McpTrustPolicy | None = None,
) -> McpPolicyDecisionArtifact:
    active_policy = policy or _load_active_policy(repo_root)
    try:
        evidence = _load_evidence(repo_root)
    except ValueError as error:
        return _decision(
            policy=active_policy,
            decision="mcp_invalid",
            risk="unknown",
            evidence_bucket="invalid",
            label="mcp_trust",
            input_hashes={},
            missing=[],
            reasons=["MCP_POLICY_INVALID_EVIDENCE", public_reason(error)],
        )

    missing = [
        item for item in active_policy.required_evidence if not getattr(evidence, item, None)
    ]
    if missing:
        return _decision(
            policy=active_policy,
            decision="mcp_insufficient_evidence",
            risk="unknown",
            evidence_bucket="insufficient",
            label=evidence.label,
            input_hashes=evidence.input_hashes(),
            missing=missing,
            reasons=["MCP_POLICY_INSUFFICIENT_EVIDENCE"],
        )

    reasons: list[str] = ["MCP_POLICY_EVALUATED"]
    if evidence.auth and evidence.auth.auth_posture_bucket == "auth_missing":
        reasons.append("MCP_POLICY_BLOCK_AUTH_MISSING")
    if evidence.descriptor and (
        evidence.descriptor.descriptor_risk_bucket == "critical"
        or "tool_poisoning_signal" in evidence.descriptor.risk_categories
    ):
        reasons.append("MCP_POLICY_BLOCK_DESCRIPTOR_POISONING")
    if evidence.permission and evidence.permission.permission_risk_bucket == "critical":
        reasons.append("MCP_POLICY_BLOCK_CRITICAL_PERMISSION_FLOW")
    if any(reason.startswith("MCP_POLICY_BLOCK") for reason in reasons):
        return _decision(
            policy=active_policy,
            decision="mcp_block",
            risk="critical",
            evidence_bucket="sufficient",
            label=evidence.label,
            input_hashes=evidence.input_hashes(),
            missing=[],
            reasons=reasons,
        )

    if (
        evidence.oauth
        and evidence.oauth.oauth_posture_bucket == "dynamic_client_registration_risk"
        and evidence.permission
        and "network_access" in evidence.permission.risk_categories
    ):
        reasons.append("MCP_POLICY_APPROVAL_OAUTH_DCR_NETWORK")
    if evidence.drift and (
        evidence.drift.permission_delta_bucket == "expanded"
        and (
            evidence.drift.metadata_changed_bucket == "changed"
            or evidence.drift.capability_changed_bucket == "changed"
        )
    ):
        reasons.append("MCP_POLICY_APPROVAL_DRIFT_PERMISSION_EXPANSION")
    if evidence.permission and evidence.permission.permission_risk_bucket == "high":
        reasons.append("MCP_POLICY_APPROVAL_HIGH_PERMISSION_RISK")
    if evidence.attestation and not verify_attestation(evidence.attestation):
        reasons.append("MCP_POLICY_APPROVAL_ATTESTATION_NOT_VERIFIED")
    if any(reason.startswith("MCP_POLICY_APPROVAL") for reason in reasons):
        return _decision(
            policy=active_policy,
            decision="mcp_requires_approval",
            risk=_max_risk(evidence),
            evidence_bucket="sufficient",
            label=evidence.label,
            input_hashes=evidence.input_hashes(),
            missing=[],
            reasons=reasons,
        )

    if _trusted(evidence):
        return _decision(
            policy=active_policy,
            decision="mcp_trusted",
            risk="low",
            evidence_bucket="sufficient",
            label=evidence.label,
            input_hashes=evidence.input_hashes(),
            missing=[],
            reasons=[*reasons, "MCP_POLICY_TRUSTED"],
        )

    return _decision(
        policy=active_policy,
        decision=active_policy.default_decision,
        risk=_max_risk(evidence),
        evidence_bucket="sufficient",
        label=evidence.label,
        input_hashes=evidence.input_hashes(),
        missing=[],
        reasons=[*reasons, "MCP_POLICY_WARN_DEFAULT"],
    )


def validate_decision_file(path: Path) -> McpPolicyDecisionArtifact:
    return validate_decision_mapping(_read_json_mapping(path, label="policy decision"))


def validate_decision_mapping(payload: Mapping[object, object]) -> McpPolicyDecisionArtifact:
    assert_mcp_public_artifact(dict(payload), source="mcp-policy-decision.json")
    try:
        artifact = McpPolicyDecisionArtifact.model_validate(dict(payload))
    except ValidationError as error:
        raise ValueError(f"invalid MCP policy decision: {error}") from error
    if artifact.artifact_hash != _artifact_hash(artifact.to_public_dict()):
        raise ValueError("invalid MCP policy decision: artifact_hash does not match content")
    return artifact


def explain_decision(artifact: McpPolicyDecisionArtifact) -> dict[str, object]:
    return {
        "schema_version": SCHEMA_VERSION,
        "decision_state": "valid",
        "label": artifact.label,
        "policy_name": artifact.policy_name,
        "policy_decision": artifact.policy_decision,
        "risk_bucket": artifact.risk_bucket,
        "evidence_bucket": artifact.evidence_bucket,
        "missing_evidence": artifact.missing_evidence,
        "reason_codes": artifact.reason_codes,
        "limitations": artifact.limitations,
    }


class _Evidence(BaseModel):
    inventory: McpInventoryArtifact | None = None
    auth: McpAuthPostureArtifact | None = None
    oauth: McpOAuthPostureArtifact | None = None
    descriptor: ToolDescriptorRiskArtifact | None = None
    drift: ToolDriftRiskArtifact | None = None
    permission: ToolPermissionRiskArtifact | None = None
    attestation: CapabilityAttestationArtifact | None = None

    @property
    def label(self) -> str:
        for artifact in (
            self.inventory,
            self.auth,
            self.oauth,
            self.descriptor,
            self.permission,
            self.attestation,
        ):
            if artifact is not None:
                return artifact.label
        return "mcp_trust"

    def input_hashes(self) -> dict[str, str]:
        hashes: dict[str, str] = {}
        for key, artifact in (
            ("inventory", self.inventory),
            ("auth", self.auth),
            ("oauth", self.oauth),
            ("descriptor", self.descriptor),
            ("drift", self.drift),
            ("permission", self.permission),
            ("attestation", self.attestation),
        ):
            if artifact is not None:
                hashes[key] = str(artifact.artifact_hash)
        return hashes


def _load_active_policy(repo_root: Path) -> McpTrustPolicy:
    loaded = load_latest(repo_root, "mcp-trust-policy.yaml")
    if isinstance(loaded, str):
        try:
            raw = yaml.safe_load(loaded)
        except yaml.YAMLError as error:
            raise ValueError(f"latest MCP trust policy is invalid YAML: {error}") from error
        if isinstance(raw, Mapping):
            return validate_policy_mapping(cast("Mapping[object, object]", raw))
    return default_policy()


def _load_evidence(repo_root: Path) -> _Evidence:
    inventory_payload = (
        load_latest(repo_root, "normalized-mcp-inventory.json")
        or load_latest(repo_root, "mcp-inventory.json")
    )
    return _Evidence(
        inventory=(
            validate_inventory(cast("Mapping[object, object]", inventory_payload))
            if isinstance(inventory_payload, Mapping)
            else None
        ),
        auth=_validate_optional(
            load_latest(repo_root, "mcp-auth-posture.json"),
            validate_auth_mapping,
        ),
        oauth=_validate_optional(
            load_latest(repo_root, "mcp-oauth-posture.json"),
            validate_oauth_mapping,
        ),
        descriptor=_validate_optional(
            load_latest(repo_root, "tool-descriptor-risk.json"),
            validate_descriptor_mapping,
        ),
        drift=_validate_optional(
            load_latest(repo_root, "tool-drift-risk.json"),
            validate_drift_mapping,
        ),
        permission=_validate_optional(
            load_latest(repo_root, "tool-permission-risk.json"),
            validate_permission_mapping,
        ),
        attestation=_validate_optional(
            load_latest(repo_root, "capability-attestation.json"),
            validate_attestation_mapping,
        ),
    )


def _validate_optional[T](
    payload: object | None,
    validator: Callable[[Mapping[object, object]], T],
) -> T | None:
    if payload is None:
        return None
    if not isinstance(payload, Mapping):
        raise ValueError("latest MCP evidence artifact must be a JSON object")
    return validator(cast("Mapping[object, object]", payload))


def _decision(
    *,
    policy: McpTrustPolicy,
    decision: PolicyDecision,
    risk: RiskBucket,
    evidence_bucket: Literal["sufficient", "insufficient", "invalid"],
    label: str,
    input_hashes: dict[str, str],
    missing: list[str],
    reasons: list[str],
) -> McpPolicyDecisionArtifact:
    artifact = McpPolicyDecisionArtifact(
        generated_at=_now(),
        label=label,
        policy_name=policy.name,
        policy_decision=decision,
        risk_bucket=risk,
        evidence_bucket=evidence_bucket,
        artifact_hash="pending",
        input_hashes=input_hashes,
        missing_evidence=missing,
        reason_codes=sorted(set(reasons)),
        limitations=policy.limitations,
    )
    data = artifact.to_public_dict()
    data["artifact_hash"] = _artifact_hash(data)
    return validate_decision_mapping(cast("Mapping[object, object]", data))


def _trusted(evidence: _Evidence) -> bool:
    if evidence.auth is None or evidence.permission is None or evidence.attestation is None:
        return False
    return (
        evidence.auth.auth_posture_bucket == "auth_required"
        and _max_risk(evidence) == "low"
        and verify_attestation(evidence.attestation)
    )


def _max_risk(evidence: _Evidence) -> RiskBucket:
    ordered: dict[str, int] = {
        "low": 0,
        "medium": 1,
        "high": 2,
        "critical": 3,
        "unknown": 4,
    }
    values = [
        evidence.auth.risk_bucket if evidence.auth else "unknown",
        evidence.oauth.risk_bucket if evidence.oauth else "unknown",
        evidence.descriptor.descriptor_risk_bucket if evidence.descriptor else "unknown",
        evidence.drift.rug_pull_risk_bucket if evidence.drift else "low",
        evidence.permission.permission_risk_bucket if evidence.permission else "unknown",
    ]
    return cast("RiskBucket", max(values, key=lambda value: ordered[str(value)]))


def public_reason(error: Exception) -> str:
    text = str(error).splitlines()[0][:80]
    return "MCP_POLICY_INVALID_DETAIL_" + hash_obj({"detail": text})[:12].upper()


def _read_json_mapping(path: Path, *, label: str) -> Mapping[object, object]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(f"{path}: invalid JSON {label}: {error}") from error
    if not isinstance(payload, Mapping):
        raise ValueError(f"{path}: {label} must be a JSON object")
    return cast("Mapping[object, object]", payload)


def _now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _artifact_hash(payload: Mapping[str, object]) -> str:
    data = dict(payload)
    data["artifact_hash"] = ""
    return hash_obj(data)
