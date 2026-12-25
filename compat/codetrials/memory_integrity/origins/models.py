"""Source-free Origin Record v1 bound to existing CodeTrials identity evidence."""

from __future__ import annotations

import re
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from codetrials.exchange.common import hash_obj
from codetrials.exchange.signing import FixtureProvider, SigningProvider
from codetrials.memory_integrity.objects.types import SourceCategory
from codetrials.memory_integrity.signing import offline_provider

_HASH = re.compile(r"^sha256:[0-9a-f]{64}$")
_ORIGIN = re.compile(r"^origin-[0-9a-f]{16,64}$")


class OriginRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = "origin-record.v1"
    artifact_type: str = "memory_origin_record"
    origin_id: str
    origin_category: str
    source_category: SourceCategory
    actor_category: str
    identity_evidence_hash: str
    attestation_evidence_hash: str | None = None
    trust_domain: str
    observed_at: str
    limitations: tuple[str, ...] = Field(min_length=1)
    signer: dict[str, object]
    signature: str

    @field_validator("origin_id")
    @classmethod
    def valid_origin_id(cls, value: str) -> str:
        if not _ORIGIN.fullmatch(value):
            raise ValueError("invalid origin id")
        return value

    @field_validator("identity_evidence_hash", "attestation_evidence_hash")
    @classmethod
    def valid_evidence_hash(cls, value: str | None) -> str | None:
        if value is not None and not _HASH.fullmatch(value):
            raise ValueError("evidence binding must be a sha256 hash")
        return value

    @field_validator("observed_at")
    @classmethod
    def valid_timestamp(cls, value: str) -> str:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            raise ValueError("observed_at must be timezone-aware")
        return value

    def signed_payload(self) -> dict[str, object]:
        return self.model_dump(mode="json", exclude={"signer", "signature"})


def build_origin_record(
    *,
    identity_evidence: object,
    origin_category: str,
    source_category: SourceCategory,
    actor_category: str,
    trust_domain: str,
    observed_at: str,
    limitations: tuple[str, ...],
    attestation_evidence: object | None = None,
    provider: SigningProvider | None = None,
) -> OriginRecord:
    signer = provider or FixtureProvider()
    identity_hash = "sha256:" + hash_obj(identity_evidence)
    origin_id = "origin-" + hash_obj(
        {
            "identity_evidence_hash": identity_hash,
            "origin_category": origin_category,
            "source_category": source_category.value,
            "trust_domain": trust_domain,
        }
    ).removeprefix("sha256:")[:24]
    unsigned = OriginRecord(
        origin_id=origin_id,
        origin_category=origin_category,
        source_category=source_category,
        actor_category=actor_category,
        identity_evidence_hash=identity_hash,
        attestation_evidence_hash=(
            "sha256:" + hash_obj(attestation_evidence)
            if attestation_evidence is not None
            else None
        ),
        trust_domain=trust_domain,
        observed_at=observed_at,
        limitations=limitations,
        signer=signer.public_material(),
        signature="pending",
    )
    return unsigned.model_copy(update={"signature": signer.sign(unsigned.signed_payload())})


def verify_origin_record(
    origin: OriginRecord,
    provider: SigningProvider | None = None,
) -> bool:
    verifier = provider or offline_provider(origin.signer)
    return verifier is not None and verifier.verify(origin.signed_payload(), origin.signature)
