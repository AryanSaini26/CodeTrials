"""Source-free MCP capability attestation fixtures and verification."""

from __future__ import annotations

import json
from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, cast

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from codetrials.change.common import hash_obj, sign_canonical, verify_signature
from codetrials.mcp_trust.privacy import assert_mcp_public_artifact

SCHEMA_VERSION = "3.5"

AttestationStatus = Literal["attested", "missing", "stale", "invalid"]
SignatureStatus = Literal["valid", "missing", "invalid"]
FreshnessBucket = Literal["fresh", "stale", "unknown"]


class CapabilityAttestationArtifact(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["3.5"] = SCHEMA_VERSION
    generated_at: str
    label: str
    server_hash: str
    tool_hash: str
    capability_hash: str
    attestation_status_bucket: AttestationStatus
    signature_status_bucket: SignatureStatus
    issuer_category: str
    freshness_bucket: FreshnessBucket
    artifact_hash: str
    proof_signature: str
    reason_codes: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_attestation(self) -> CapabilityAttestationArtifact:
        if not self.server_hash or not self.tool_hash or not self.capability_hash:
            raise ValueError("server_hash, tool_hash, and capability_hash are required")
        if not self.artifact_hash:
            raise ValueError("artifact_hash is required")
        return self

    def to_public_dict(self) -> dict[str, object]:
        return self.model_dump(mode="json")


def generate_fixture_attestation(
    *,
    status: AttestationStatus = "attested",
    freshness: FreshnessBucket = "fresh",
    issuer_category: str = "local_demo",
) -> CapabilityAttestationArtifact:
    signature_status: SignatureStatus = "valid" if status == "attested" else "missing"
    reason_codes = ["MCP_CAPABILITY_ATTESTATION_READY"]
    if status in {"missing", "stale"}:
        reason_codes.append("MCP_CAPABILITY_ATTESTATION_MISSING")
    artifact = CapabilityAttestationArtifact(
        generated_at=_now(),
        label="local_demo",
        server_hash=hash_obj({"server": "local_demo_mcp_server"}),
        tool_hash=hash_obj({"tool": "local_demo_tool"}),
        capability_hash=hash_obj({"capability": "source_free_fixture_capability"}),
        attestation_status_bucket=status,
        signature_status_bucket=signature_status,
        issuer_category=_safe_category(issuer_category),
        freshness_bucket=freshness,
        artifact_hash="pending",
        proof_signature="pending",
        reason_codes=reason_codes,
    )
    data = artifact.to_public_dict()
    data["artifact_hash"] = _artifact_hash(data)
    data["proof_signature"] = sign_canonical(_signed_payload(data))
    return validate_attestation_mapping(cast("Mapping[object, object]", data))


def validate_attestation_file(path: Path) -> CapabilityAttestationArtifact:
    return validate_attestation_mapping(_read_mapping(path))


def validate_attestation_mapping(
    payload: Mapping[object, object],
) -> CapabilityAttestationArtifact:
    assert_mcp_public_artifact(dict(payload), source="capability-attestation.json")
    try:
        artifact = CapabilityAttestationArtifact.model_validate(dict(payload))
    except ValidationError as error:
        raise ValueError(f"invalid MCP capability attestation: {error}") from error
    if artifact.artifact_hash != _artifact_hash(artifact.to_public_dict()):
        raise ValueError(
            "invalid MCP capability attestation: artifact_hash does not match content"
        )
    return artifact


def verify_attestation_file(path: Path) -> bool:
    return verify_attestation(validate_attestation_file(path))


def verify_attestation(artifact: CapabilityAttestationArtifact) -> bool:
    payload = artifact.to_public_dict()
    signature = artifact.proof_signature
    if not verify_signature(_signed_payload(payload), signature):
        return False
    return (
        artifact.attestation_status_bucket == "attested"
        and artifact.signature_status_bucket == "valid"
        and artifact.freshness_bucket == "fresh"
    )


def explain_attestation(artifact: CapabilityAttestationArtifact) -> dict[str, object]:
    return {
        "schema_version": SCHEMA_VERSION,
        "attestation_state": "valid",
        "label": artifact.label,
        "attestation_status_bucket": artifact.attestation_status_bucket,
        "signature_status_bucket": artifact.signature_status_bucket,
        "issuer_category": artifact.issuer_category,
        "freshness_bucket": artifact.freshness_bucket,
        "verification_passed": verify_attestation(artifact),
        "reason_codes": artifact.reason_codes,
    }


def _now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _read_mapping(path: Path) -> Mapping[object, object]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(f"{path}: invalid JSON attestation: {error}") from error
    if not isinstance(payload, Mapping):
        raise ValueError(f"{path}: attestation must be a JSON object")
    return cast("Mapping[object, object]", payload)


def _artifact_hash(payload: Mapping[str, object]) -> str:
    data = dict(payload)
    data["artifact_hash"] = ""
    data["proof_signature"] = ""
    return hash_obj(data)


def _signed_payload(payload: Mapping[str, object]) -> dict[str, object]:
    data = dict(payload)
    data["proof_signature"] = ""
    return data


def _safe_category(value: str) -> str:
    cleaned = "".join(ch if ch.isalnum() or ch == "_" else "_" for ch in value.lower())
    return cleaned.strip("_")[:48] or "local_demo"
