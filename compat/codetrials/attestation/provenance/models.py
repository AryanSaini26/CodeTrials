"""Source-free artifact and provenance-result models."""

from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

ArtifactType = Literal[
    "oci_image", "executable", "python_package", "javascript_package", "model_artifact",
    "tool_bundle", "configuration_bundle", "policy_bundle",
]
_DIGEST = re.compile(r"^[a-z0-9][a-z0-9+._-]*:[0-9a-f]{32,}$")


class ArtifactIdentity(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: Literal["4.8"] = "4.8"
    artifact_id: str
    artifact_type: ArtifactType
    digest: str
    media_type: str = "application/octet-stream"
    platform_category: str = "unspecified"
    size_bytes: int | None = Field(default=None, ge=0)

    @field_validator("digest")
    @classmethod
    def digest_is_content_addressed(cls, value: str) -> str:
        if not _DIGEST.fullmatch(value):
            raise ValueError("digest must be an algorithm-prefixed lowercase hex digest")
        return value


class ProvenanceVerificationResult(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: Literal["4.8"] = "4.8"
    result_type: Literal["provenance_verification_result"] = "provenance_verification_result"
    artifact_id: str
    artifact_digest: str
    status: Literal["verified", "verified_with_limitations", "verification_failed"]
    formats: list[str]
    verified_claims: list[str]
    failed_claims: list[str]
    limitations: list[str]
    chain_hash: str
    sbom_hash: str | None = None
    signer: dict[str, object]
    signature: str
    privacy: str = "source-free provenance result; digests and reason categories only"

    def signed_payload(self) -> dict[str, object]:
        payload = self.model_dump(mode="json", exclude={"signature", "signer"})
        return payload
