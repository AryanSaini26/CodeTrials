"""Signed source-free MCP Trust proof artifacts."""

from __future__ import annotations

import json
import zipfile
from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, cast

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from codetrials.change.common import hash_obj, sign_canonical, verify_signature
from codetrials.mcp_trust.evidence import (
    McpTrustEvidenceBundle,
    build_evidence_bundle,
    current_required_hashes,
    validate_evidence_mapping,
)
from codetrials.mcp_trust.privacy import assert_mcp_public_artifact, contained_output_path
from codetrials.mcp_trust.store import latest_dir, load_latest

SCHEMA_VERSION = "3.5"


class McpTrustProofArtifact(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["3.5"] = SCHEMA_VERSION
    generated_at: str
    label: str
    proof_status: Literal["mcp_proof_valid", "mcp_proof_invalid"]
    evidence_bundle_hash: str
    covered_artifact_hashes: dict[str, str] = Field(default_factory=dict)
    missing_required_artifacts: list[str] = Field(default_factory=list)
    current_mismatch_artifacts: list[str] = Field(default_factory=list)
    artifact_hash: str
    proof_signature: str
    limitations: list[str] = Field(default_factory=list)
    reason_codes: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_proof(self) -> McpTrustProofArtifact:
        if not self.evidence_bundle_hash or not self.artifact_hash:
            raise ValueError("evidence_bundle_hash and artifact_hash are required")
        if not self.proof_signature:
            raise ValueError("proof_signature is required")
        return self

    def to_public_dict(self) -> dict[str, object]:
        return self.model_dump(mode="json")


def build_proof(repo_root: Path) -> McpTrustProofArtifact:
    evidence_payload = load_latest(repo_root, "mcp-trust-evidence-bundle.json")
    if isinstance(evidence_payload, Mapping):
        evidence = validate_evidence_mapping(cast("Mapping[object, object]", evidence_payload))
    else:
        evidence = build_evidence_bundle(repo_root)
    return build_proof_from_evidence(evidence)


def build_proof_from_evidence(evidence: McpTrustEvidenceBundle) -> McpTrustProofArtifact:
    valid = evidence.evidence_status == "complete" and not evidence.missing_required_artifacts
    reason_codes = ["MCP_PROOF_VALID" if valid else "MCP_PROOF_INVALID"]
    if evidence.missing_required_artifacts:
        reason_codes.append("MCP_POLICY_INSUFFICIENT_EVIDENCE")
    artifact = McpTrustProofArtifact(
        generated_at=_now(),
        label=evidence.label,
        proof_status="mcp_proof_valid" if valid else "mcp_proof_invalid",
        evidence_bundle_hash=evidence.artifact_hash,
        covered_artifact_hashes=dict(evidence.required_artifact_hashes),
        missing_required_artifacts=list(evidence.missing_required_artifacts),
        current_mismatch_artifacts=[],
        artifact_hash="pending",
        proof_signature="pending",
        limitations=[
            "proof_signs_source_free_mcp_trust_artifact_hashes_only",
            "proof_verifies_recorded_evidence_not_global_runtime_safety",
        ],
        reason_codes=reason_codes,
    )
    data = artifact.to_public_dict()
    data["artifact_hash"] = _artifact_hash(data)
    data["proof_signature"] = sign_canonical(_signed_payload(data))
    return validate_proof_mapping(cast("Mapping[object, object]", data))


def validate_proof_file(path: Path) -> McpTrustProofArtifact:
    return validate_proof_mapping(_read_mapping(path))


def validate_proof_mapping(payload: Mapping[object, object]) -> McpTrustProofArtifact:
    assert_mcp_public_artifact(dict(payload), source="mcp-trust-proof.json")
    try:
        artifact = McpTrustProofArtifact.model_validate(dict(payload))
    except ValidationError as error:
        raise ValueError(f"invalid MCP Trust proof: {error}") from error
    if artifact.artifact_hash != _artifact_hash(artifact.to_public_dict()):
        raise ValueError("invalid MCP Trust proof: artifact_hash mismatch")
    return artifact


def verify_proof_file(path: Path, *, repo_root: Path | None = None) -> bool:
    artifact = validate_proof_file(path)
    return verify_proof(artifact, repo_root=repo_root)


def verify_proof(artifact: McpTrustProofArtifact, *, repo_root: Path | None = None) -> bool:
    payload = artifact.to_public_dict()
    if not verify_signature(_signed_payload(payload), artifact.proof_signature):
        return False
    if artifact.proof_status != "mcp_proof_valid" or artifact.missing_required_artifacts:
        return False
    if repo_root is not None:
        current = current_required_hashes(repo_root)
        if current != artifact.covered_artifact_hashes:
            return False
    return True


def explain_proof(
    artifact: McpTrustProofArtifact,
    *,
    repo_root: Path | None = None,
) -> dict[str, object]:
    mismatches: list[str] = []
    if repo_root is not None:
        current = current_required_hashes(repo_root)
        expected_keys = set(artifact.covered_artifact_hashes)
        current_keys = set(current)
        mismatches = sorted(
            key
            for key in expected_keys | current_keys
            if current.get(key) != artifact.covered_artifact_hashes.get(key)
        )
    return {
        "schema_version": SCHEMA_VERSION,
        "proof_state": "valid",
        "label": artifact.label,
        "proof_status": artifact.proof_status,
        "signature_verified": verify_signature(
            _signed_payload(artifact.to_public_dict()),
            artifact.proof_signature,
        ),
        "latest_artifact_match": not mismatches,
        "current_mismatch_artifacts": mismatches,
        "missing_required_artifacts": artifact.missing_required_artifacts,
        "reason_codes": artifact.reason_codes,
        "limitations": artifact.limitations,
    }


def write_proof_bundle(repo_root: Path, out: Path) -> Path:
    """Write a compact zip containing proof plus source-free latest artifacts."""

    root = latest_dir(repo_root)
    target = contained_output_path(repo_root, out)
    target.parent.mkdir(parents=True, exist_ok=True)
    entries = [
        "mcp-trust-evidence-bundle.json",
        "mcp-trust-proof.json",
        "mcp-bom.json",
        "mcp-policy-decision.json",
    ]
    manifest = {
        "schema_version": SCHEMA_VERSION,
        "bundle_kind": "mcp_trust_proof_bundle",
        "entries": [entry for entry in entries if (root / entry).is_file()],
        "reason_codes": ["MCP_PROOF_VALID"],
        "limitations": ["bundle_contains_source_free_mcp_trust_artifacts_only"],
    }
    assert_mcp_public_artifact(manifest, source="mcp-trust-proof-bundle-manifest.json")
    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("manifest.json", json.dumps(manifest, indent=2, sort_keys=True) + "\n")
        for entry in entries:
            artifact = load_latest(repo_root, entry)
            if artifact is None:
                continue
            assert_mcp_public_artifact(artifact, source=entry)
            content = (
                artifact
                if isinstance(artifact, str)
                else json.dumps(artifact, indent=2, sort_keys=True) + "\n"
            )
            archive.writestr(entry, content)
    return target


def _read_mapping(path: Path) -> Mapping[object, object]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(f"{path}: invalid JSON MCP Trust proof: {error}") from error
    if not isinstance(payload, Mapping):
        raise ValueError(f"{path}: MCP Trust proof must be a JSON object")
    return cast("Mapping[object, object]", payload)


def _signed_payload(payload: Mapping[str, object]) -> dict[str, object]:
    data = dict(payload)
    data["proof_signature"] = ""
    return data


def _now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _artifact_hash(payload: Mapping[str, object]) -> str:
    data = dict(payload)
    data["artifact_hash"] = ""
    data["proof_signature"] = ""
    return hash_obj(data)
