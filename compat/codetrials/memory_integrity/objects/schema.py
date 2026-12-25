"""Memory Object v1 schema, signing, and offline verification."""

from __future__ import annotations

import re
from datetime import UTC, datetime
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from codetrials.exchange.common import hash_obj
from codetrials.exchange.signing import (
    Ed25519Provider,
    FixtureProvider,
    SigningProvider,
)
from codetrials.memory_integrity.objects.lifecycle import lifecycle_errors
from codetrials.memory_integrity.objects.scopes import ScopeBinding, SubjectBinding
from codetrials.memory_integrity.objects.types import (
    AuthorityClass,
    InfluenceLevel,
    LifecycleStatus,
    MemoryType,
    PurposeCategory,
    SensitivityLabel,
    SourceCategory,
)
from codetrials.memory_integrity.signing import offline_provider

_HASH = re.compile(r"^sha256:[0-9a-f]{64}$")
_OBJECT_ID = re.compile(r"^mem-[0-9a-f]{16,64}$")
_ORIGIN_ID = re.compile(r"^origin-[0-9a-f]{16,64}$")


def _instant(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("timestamp must include a UTC offset")
    return parsed.astimezone(UTC)


class ValidTime(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    valid_from: str
    valid_until: str | None = None

    @model_validator(mode="after")
    def ordered(self) -> Self:
        start = _instant(self.valid_from)
        if self.valid_until is not None and _instant(self.valid_until) <= start:
            raise ValueError("valid_until must be after valid_from")
        return self


class OriginBinding(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    origin_id: str
    origin_category: str
    identity_evidence_hash: str

    @field_validator("origin_id")
    @classmethod
    def valid_origin_id(cls, value: str) -> str:
        if not _ORIGIN_ID.fullmatch(value):
            raise ValueError("invalid anonymous origin id")
        return value

    @field_validator("identity_evidence_hash")
    @classmethod
    def valid_identity_hash(cls, value: str) -> str:
        if not _HASH.fullmatch(value):
            raise ValueError("must be a sha256 content hash")
        return value


class RetentionPolicy(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    policy: str
    retain_until: str | None = None
    deletion_required: bool = True
    legal_hold: bool = False

    @field_validator("policy")
    @classmethod
    def controlled_policy(cls, value: str) -> str:
        allowed = {"ephemeral", "standard", "regulated", "legal_hold", "tombstone_only"}
        if value not in allowed:
            raise ValueError("unsupported retention policy")
        return value

    @model_validator(mode="after")
    def consistent(self) -> Self:
        if self.retain_until is not None:
            _instant(self.retain_until)
        if self.policy == "legal_hold" and not self.legal_hold:
            raise ValueError("legal_hold policy requires legal_hold=true")
        return self


class MemoryObject(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = "memory-object.v1"
    artifact_type: str = "memory_object"
    object_id: str
    scope: ScopeBinding
    subject: SubjectBinding
    memory_type: MemoryType
    origin: OriginBinding
    source_category: SourceCategory
    source_evidence_hash: str
    content_hash: str
    authority_class: AuthorityClass
    influence_level: InfluenceLevel
    sensitivity_label: SensitivityLabel
    purpose_restrictions: tuple[PurposeCategory, ...]
    valid_time: ValidTime
    recorded_time: str
    superseded_at: str | None = None
    lifecycle_status: LifecycleStatus
    derivation_references: tuple[str, ...] = ()
    corroboration_references: tuple[str, ...] = ()
    retention_policy: RetentionPolicy
    limitations: tuple[str, ...] = Field(min_length=1)
    signer: dict[str, object]
    signature: str

    @field_validator("object_id")
    @classmethod
    def valid_object_id(cls, value: str) -> str:
        if not _OBJECT_ID.fullmatch(value):
            raise ValueError("invalid Memory Object id")
        return value

    @field_validator("source_evidence_hash", "content_hash")
    @classmethod
    def valid_hash(cls, value: str) -> str:
        if not _HASH.fullmatch(value):
            raise ValueError("must be a sha256 content hash")
        return value

    @field_validator("recorded_time")
    @classmethod
    def recorded_time_is_aware(cls, value: str) -> str:
        _instant(value)
        return value

    @field_validator("superseded_at")
    @classmethod
    def superseded_time_is_aware(cls, value: str | None) -> str | None:
        if value is not None:
            _instant(value)
        return value

    @field_validator(
        "purpose_restrictions",
        "derivation_references",
        "corroboration_references",
        "limitations",
    )
    @classmethod
    def unique_values(cls, value: tuple[object, ...]) -> tuple[object, ...]:
        if len(value) != len(set(value)):
            raise ValueError("values must be unique")
        return value

    @model_validator(mode="after")
    def valid_bindings_and_lifecycle(self) -> Self:
        if not self.purpose_restrictions:
            raise ValueError("at least one purpose restriction is required")
        references = (*self.derivation_references, *self.corroboration_references)
        if self.object_id in references:
            raise ValueError("Memory Object cannot reference itself")
        errors = lifecycle_errors(
            self.lifecycle_status, self.authority_class, self.influence_level
        )
        if errors:
            raise ValueError("; ".join(errors))
        if _instant(self.recorded_time) < _instant(self.valid_time.valid_from):
            raise ValueError("recorded_time cannot precede valid_from")
        if self.superseded_at is not None and (
            _instant(self.superseded_at) < _instant(self.recorded_time)
        ):
            raise ValueError("superseded_at cannot precede recorded_time")
        if self.lifecycle_status is LifecycleStatus.SUPERSEDED and self.superseded_at is None:
            raise ValueError("superseded lifecycle requires superseded_at")
        return self

    def signed_payload(self) -> dict[str, object]:
        return self.model_dump(mode="json", exclude={"signature", "signer"})

    def digest(self) -> str:
        return hash_obj(self.model_dump(mode="json"))


def build_memory_object(
    *,
    scope: ScopeBinding,
    subject: SubjectBinding,
    memory_type: MemoryType,
    origin: OriginBinding,
    source_category: SourceCategory,
    source_evidence_hash: str,
    content_hash: str,
    authority_class: AuthorityClass,
    influence_level: InfluenceLevel,
    sensitivity_label: SensitivityLabel,
    purpose_restrictions: tuple[PurposeCategory, ...],
    valid_time: ValidTime,
    recorded_time: str,
    superseded_at: str | None = None,
    lifecycle_status: LifecycleStatus,
    retention_policy: RetentionPolicy,
    limitations: tuple[str, ...],
    derivation_references: tuple[str, ...] = (),
    corroboration_references: tuple[str, ...] = (),
    provider: SigningProvider | None = None,
) -> MemoryObject:
    signer = provider or FixtureProvider()
    seed: dict[str, object] = {
        "scope": scope.model_dump(mode="json"),
        "subject": subject.model_dump(mode="json"),
        "memory_type": memory_type.value,
        "origin": origin.model_dump(mode="json"),
        "source_evidence_hash": source_evidence_hash,
        "content_hash": content_hash,
        "recorded_time": recorded_time,
    }
    object_id = "mem-" + hash_obj(seed).removeprefix("sha256:")[:24]
    unsigned = MemoryObject(
        object_id=object_id,
        scope=scope,
        subject=subject,
        memory_type=memory_type,
        origin=origin,
        source_category=source_category,
        source_evidence_hash=source_evidence_hash,
        content_hash=content_hash,
        authority_class=authority_class,
        influence_level=influence_level,
        sensitivity_label=sensitivity_label,
        purpose_restrictions=purpose_restrictions,
        valid_time=valid_time,
        recorded_time=recorded_time,
        superseded_at=superseded_at,
        lifecycle_status=lifecycle_status,
        derivation_references=derivation_references,
        corroboration_references=corroboration_references,
        retention_policy=retention_policy,
        limitations=limitations,
        signer=signer.public_material(),
        signature="pending",
    )
    return unsigned.model_copy(update={"signature": signer.sign(unsigned.signed_payload())})


def verify_memory_object(
    memory: MemoryObject,
    provider: SigningProvider | None = None,
) -> bool:
    verifier = provider or offline_provider(memory.signer)
    if verifier is None or not verifier.verify(memory.signed_payload(), memory.signature):
        return False
    expected_id = "mem-" + hash_obj(
        {
            "scope": memory.scope.model_dump(mode="json"),
            "subject": memory.subject.model_dump(mode="json"),
            "memory_type": memory.memory_type.value,
            "origin": memory.origin.model_dump(mode="json"),
            "source_evidence_hash": memory.source_evidence_hash,
            "content_hash": memory.content_hash,
            "recorded_time": memory.recorded_time,
        }
    ).removeprefix("sha256:")[:24]
    return memory.object_id == expected_id


__all__ = [
    "Ed25519Provider",
    "MemoryObject",
    "OriginBinding",
    "RetentionPolicy",
    "ValidTime",
    "build_memory_object",
    "verify_memory_object",
]
