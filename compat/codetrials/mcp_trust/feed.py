"""Source-free MCP Trust feed adapters for existing CodeTrials systems."""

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
FeedTarget = Literal["gateway", "change", "trust", "live", "adr"]


class McpTrustFeedArtifact(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["3.5"] = SCHEMA_VERSION
    generated_at: str
    feed_target: FeedTarget
    label: str
    server_hashes: list[str] = Field(default_factory=list)
    tool_hashes: list[str] = Field(default_factory=list)
    tool_categories: list[str] = Field(default_factory=list)
    auth_posture_bucket: str
    descriptor_risk_bucket: str
    permission_risk_bucket: str
    policy_decision_bucket: str
    proof_status_bucket: str
    evidence_freshness_bucket: Literal["fresh", "partial", "missing"]
    artifact_hashes: dict[str, str] = Field(default_factory=dict)
    reason_codes: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    artifact_hash: str

    @model_validator(mode="after")
    def validate_feed(self) -> McpTrustFeedArtifact:
        if not self.artifact_hash:
            raise ValueError("artifact_hash is required")
        return self

    def to_public_dict(self) -> dict[str, object]:
        return self.model_dump(mode="json")


def build_feed(repo_root: Path, target: FeedTarget) -> McpTrustFeedArtifact:
    inventory = _latest_mapping(repo_root, "normalized-mcp-inventory.json")
    auth = _latest_mapping(repo_root, "mcp-auth-posture.json")
    descriptor = _latest_mapping(repo_root, "tool-descriptor-risk.json")
    permission = _latest_mapping(repo_root, "tool-permission-risk.json")
    policy = _latest_mapping(repo_root, "mcp-policy-decision.json")
    proof = _latest_mapping(repo_root, "mcp-trust-proof.json")
    bom = _latest_mapping(repo_root, "mcp-bom.json")
    artifacts = {
        "inventory": inventory,
        "auth": auth,
        "descriptor": descriptor,
        "permission": permission,
        "policy_decision": policy,
        "proof": proof,
        "mcp_bom": bom,
    }
    missing = [name for name, artifact in artifacts.items() if artifact is None]
    reason_codes = [
        "MCP_FEED_READY",
        *([] if not missing else ["MCP_POLICY_INSUFFICIENT_EVIDENCE"]),
    ]
    feed = McpTrustFeedArtifact(
        generated_at=_now(),
        feed_target=target,
        label=_label(artifacts),
        server_hashes=_server_hashes(inventory, auth, descriptor, permission, bom),
        tool_hashes=_list(inventory, "tool_hashes") or _list(bom, "tool_hashes"),
        tool_categories=_list(inventory, "tool_categories") or _list(bom, "tool_categories"),
        auth_posture_bucket=_string(auth, "auth_posture_bucket", default="unknown"),
        descriptor_risk_bucket=_string(
            descriptor,
            "descriptor_risk_bucket",
            default="unknown",
        ),
        permission_risk_bucket=_string(
            permission,
            "permission_risk_bucket",
            default="unknown",
        ),
        policy_decision_bucket=_string(policy, "policy_decision", default="unknown"),
        proof_status_bucket=_string(proof, "proof_status", default="unknown"),
        evidence_freshness_bucket="partial" if missing else "fresh",
        artifact_hashes={
            name: str(artifact["artifact_hash"])
            for name, artifact in artifacts.items()
            if artifact is not None and isinstance(artifact.get("artifact_hash"), str)
        },
        reason_codes=reason_codes,
        limitations=[
            "feed_contains_source_free_hashes_buckets_categories_and_reason_codes_only",
            f"{target}_adapter_consumers_must_enforce_their_own_runtime_controls",
        ],
        artifact_hash="pending",
    )
    data = feed.to_public_dict()
    data["artifact_hash"] = _artifact_hash(data)
    return validate_feed_mapping(cast("Mapping[object, object]", data))


def validate_feed_file(path: Path) -> McpTrustFeedArtifact:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(f"{path}: invalid JSON MCP Trust feed: {error}") from error
    if not isinstance(payload, Mapping):
        raise ValueError(f"{path}: MCP Trust feed must be a JSON object")
    return validate_feed_mapping(cast("Mapping[object, object]", payload))


def validate_feed_mapping(payload: Mapping[object, object]) -> McpTrustFeedArtifact:
    assert_mcp_public_artifact(dict(payload), source="mcp-trust-feed.json")
    try:
        artifact = McpTrustFeedArtifact.model_validate(dict(payload))
    except ValidationError as error:
        raise ValueError(f"invalid MCP Trust feed: {error}") from error
    if artifact.artifact_hash != _artifact_hash(artifact.to_public_dict()):
        raise ValueError("invalid MCP Trust feed: artifact_hash mismatch")
    return artifact


def explain_feed(artifact: McpTrustFeedArtifact) -> dict[str, object]:
    return {
        "schema_version": SCHEMA_VERSION,
        "feed_state": "valid",
        "feed_target": artifact.feed_target,
        "label": artifact.label,
        "policy_decision_bucket": artifact.policy_decision_bucket,
        "proof_status_bucket": artifact.proof_status_bucket,
        "evidence_freshness_bucket": artifact.evidence_freshness_bucket,
        "reason_codes": artifact.reason_codes,
        "limitations": artifact.limitations,
    }


def _latest_mapping(repo_root: Path, name: str) -> Mapping[str, object] | None:
    payload = load_latest(repo_root, name)
    if not isinstance(payload, Mapping):
        return None
    mapped = {
        str(key): value
        for key, value in cast("Mapping[object, object]", payload).items()
    }
    assert_mcp_public_artifact(mapped, source=name)
    return mapped


def _label(artifacts: Mapping[str, Mapping[str, object] | None]) -> str:
    for artifact in artifacts.values():
        if artifact is not None and isinstance(artifact.get("label"), str):
            return cast("str", artifact["label"])
    return "mcp_trust"


def _server_hashes(*artifacts: Mapping[str, object] | None) -> list[str]:
    values: set[str] = set()
    for artifact in artifacts:
        if artifact is None:
            continue
        hashes = artifact.get("server_hashes")
        if isinstance(hashes, list):
            values.update(str(item) for item in cast("list[object]", hashes))
        value = artifact.get("server_hash")
        if isinstance(value, str):
            values.add(value)
    return sorted(values)


def _list(artifact: Mapping[str, object] | None, key: str) -> list[str]:
    if artifact is None:
        return []
    value = artifact.get(key)
    if not isinstance(value, list):
        return []
    return sorted({str(item) for item in cast("list[object]", value)})


def _string(artifact: Mapping[str, object] | None, key: str, *, default: str) -> str:
    if artifact is None:
        return default
    value = artifact.get(key)
    return str(value) if isinstance(value, str) else default


def _now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _artifact_hash(payload: Mapping[str, object]) -> str:
    data = dict(payload)
    data["artifact_hash"] = ""
    return hash_obj(data)
