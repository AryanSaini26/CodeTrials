"""Source-free MCP Trust evidence bundle builder."""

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

REQUIRED_ARTIFACTS: dict[str, str] = {
    "inventory": "normalized-mcp-inventory.json",
    "auth": "mcp-auth-posture.json",
    "oauth": "mcp-oauth-posture.json",
    "descriptor": "tool-descriptor-risk.json",
    "drift": "tool-drift-risk.json",
    "permission": "tool-permission-risk.json",
    "attestation": "capability-attestation.json",
    "policy_decision": "mcp-policy-decision.json",
    "mcp_bom": "mcp-bom.json",
}

OPTIONAL_ARTIFACTS: dict[str, str] = {
    "policy_template": "mcp-trust-policy.yaml",
    "report_html": "mcp-trust-report.html",
    "report_markdown": "mcp-trust-report.md",
}


class McpTrustEvidenceBundle(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["3.5"] = SCHEMA_VERSION
    generated_at: str
    label: str
    evidence_status: Literal["complete", "partial", "invalid"]
    required_artifact_hashes: dict[str, str] = Field(default_factory=dict)
    optional_artifact_hashes: dict[str, str] = Field(default_factory=dict)
    missing_required_artifacts: list[str] = Field(default_factory=list)
    malformed_artifacts: list[str] = Field(default_factory=list)
    evidence_hash: str
    artifact_hash: str
    limitations: list[str] = Field(default_factory=list)
    reason_codes: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_bundle(self) -> McpTrustEvidenceBundle:
        if not self.evidence_hash or not self.artifact_hash:
            raise ValueError("evidence_hash and artifact_hash are required")
        if (
            self.evidence_status == "complete"
            and (self.missing_required_artifacts or self.malformed_artifacts)
        ):
            raise ValueError("complete evidence cannot include missing or malformed artifacts")
        return self

    def to_public_dict(self) -> dict[str, object]:
        return self.model_dump(mode="json")


def build_evidence_bundle(repo_root: Path) -> McpTrustEvidenceBundle:
    required_hashes: dict[str, str] = {}
    optional_hashes: dict[str, str] = {}
    missing: list[str] = []
    malformed: list[str] = []
    label = "mcp_trust"

    for key, name in REQUIRED_ARTIFACTS.items():
        try:
            result = _load_public_latest(repo_root, name)
        except ValueError:
            malformed.append(key)
            continue
        if result is None:
            missing.append(key)
            continue
        artifact_hash, maybe_label = result
        required_hashes[key] = artifact_hash
        label = maybe_label or label

    for key, name in OPTIONAL_ARTIFACTS.items():
        try:
            result = _load_public_latest(repo_root, name)
        except ValueError:
            malformed.append(key)
            continue
        if result is not None:
            artifact_hash, maybe_label = result
            optional_hashes[key] = artifact_hash
            label = maybe_label or label

    reason_codes = ["MCP_EVIDENCE_BUNDLE_READY"]
    if missing:
        reason_codes.append("MCP_POLICY_INSUFFICIENT_EVIDENCE")
    if malformed:
        reason_codes.append("MCP_INVENTORY_INVALID")
    artifact = McpTrustEvidenceBundle(
        generated_at=_now(),
        label=label,
        evidence_status="invalid" if malformed else ("partial" if missing else "complete"),
        required_artifact_hashes=required_hashes,
        optional_artifact_hashes=optional_hashes,
        missing_required_artifacts=sorted(missing),
        malformed_artifacts=sorted(malformed),
        evidence_hash=_evidence_hash(required_hashes, optional_hashes),
        artifact_hash="pending",
        limitations=[
            "evidence_bundle_contains_hashes_status_buckets_and_reason_codes_only",
            "evidence_bundle_does_not_include_raw_mcp_content_or_tool_outputs",
        ],
        reason_codes=reason_codes,
    )
    data = artifact.to_public_dict()
    data["artifact_hash"] = _artifact_hash(data)
    return validate_evidence_mapping(cast("Mapping[object, object]", data))


def validate_evidence_file(path: Path) -> McpTrustEvidenceBundle:
    return validate_evidence_mapping(_read_mapping(path))


def validate_evidence_mapping(payload: Mapping[object, object]) -> McpTrustEvidenceBundle:
    assert_mcp_public_artifact(dict(payload), source="mcp-trust-evidence-bundle.json")
    try:
        artifact = McpTrustEvidenceBundle.model_validate(dict(payload))
    except ValidationError as error:
        raise ValueError(f"invalid MCP Trust evidence bundle: {error}") from error
    if artifact.evidence_hash != _evidence_hash(
        artifact.required_artifact_hashes,
        artifact.optional_artifact_hashes,
    ):
        raise ValueError("invalid MCP Trust evidence bundle: evidence_hash mismatch")
    if artifact.artifact_hash != _artifact_hash(artifact.to_public_dict()):
        raise ValueError("invalid MCP Trust evidence bundle: artifact_hash mismatch")
    return artifact


def explain_evidence(artifact: McpTrustEvidenceBundle) -> dict[str, object]:
    return {
        "schema_version": SCHEMA_VERSION,
        "evidence_state": "valid",
        "label": artifact.label,
        "evidence_status": artifact.evidence_status,
        "required_artifact_count": len(artifact.required_artifact_hashes),
        "optional_artifact_count": len(artifact.optional_artifact_hashes),
        "missing_required_artifacts": artifact.missing_required_artifacts,
        "malformed_artifacts": artifact.malformed_artifacts,
        "reason_codes": artifact.reason_codes,
        "limitations": artifact.limitations,
    }


def current_required_hashes(repo_root: Path) -> dict[str, str]:
    hashes: dict[str, str] = {}
    for key, name in REQUIRED_ARTIFACTS.items():
        result = _load_public_latest(repo_root, name)
        if result is not None:
            hashes[key] = result[0]
    return hashes


def _load_public_latest(repo_root: Path, name: str) -> tuple[str, str | None] | None:
    payload = load_latest(repo_root, name)
    if payload is None:
        return None
    assert_mcp_public_artifact(payload, source=name)
    label: str | None = None
    public_payload: object = payload
    if isinstance(payload, Mapping):
        mapped_payload = {
            str(key): value
            for key, value in cast("Mapping[object, object]", payload).items()
        }
        public_payload = mapped_payload
        if isinstance(mapped_payload.get("label"), str):
            label = cast("str", mapped_payload["label"])
    return hash_obj(public_payload), label


def _evidence_hash(required_hashes: Mapping[str, str], optional_hashes: Mapping[str, str]) -> str:
    return hash_obj({
        "required_artifact_hashes": dict(required_hashes),
        "optional_artifact_hashes": dict(optional_hashes),
    })


def _read_mapping(path: Path) -> Mapping[object, object]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(f"{path}: invalid JSON MCP Trust evidence bundle: {error}") from error
    if not isinstance(payload, Mapping):
        raise ValueError(f"{path}: MCP Trust evidence bundle must be a JSON object")
    return cast("Mapping[object, object]", payload)


def _now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _artifact_hash(payload: Mapping[str, object]) -> str:
    data = dict(payload)
    data["artifact_hash"] = ""
    return hash_obj(data)
