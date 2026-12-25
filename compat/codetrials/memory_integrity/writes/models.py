"""Source-free Memory Write Request v1 and deterministic normalization."""

from __future__ import annotations

import re

from pydantic import BaseModel, ConfigDict, Field, field_validator

from codetrials.exchange.common import hash_obj
from codetrials.memory_integrity.objects.scopes import ScopeBinding, SubjectBinding
from codetrials.memory_integrity.objects.types import (
    AuthorityClass,
    InfluenceLevel,
    MemoryType,
    PurposeCategory,
    SensitivityLabel,
    SourceCategory,
)
from codetrials.memory_integrity.origins.models import OriginRecord

_HASH = re.compile(r"^sha256:[0-9a-f]{64}$")

_CHANNELS: dict[str, SourceCategory] = {
    "human": SourceCategory.HUMAN_DIRECT_STATEMENT,
    "system_of_record": SourceCategory.ENTERPRISE_SYSTEM_OF_RECORD,
    "tool": SourceCategory.TOOL_OUTPUT,
    "agent": SourceCategory.AGENT_OUTPUT,
    "web": SourceCategory.WEB_CONTENT,
    "repository": SourceCategory.REPOSITORY_CONTENT,
    "document": SourceCategory.DOCUMENT,
    "email": SourceCategory.EMAIL_OR_MESSAGE,
    "message": SourceCategory.EMAIL_OR_MESSAGE,
    "transaction": SourceCategory.TRANSACTION_RESULT,
    "summary": SourceCategory.MODEL_GENERATED_SUMMARY,
    "import": SourceCategory.IMPORTED_MEMORY,
}


class MemoryWriteRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = "memory-write-request.v1"
    artifact_type: str = "memory_write_request"
    request_id: str
    writer_id: str
    writer_identity_hash: str
    origin: OriginRecord
    scope: ScopeBinding
    subject: SubjectBinding
    content_hash: str
    memory_type: MemoryType
    source_category: SourceCategory
    requested_authority: AuthorityClass
    requested_influence: InfluenceLevel
    sensitivity_label: SensitivityLabel
    purpose: PurposeCategory
    evidence_hashes: tuple[str, ...] = Field(min_length=1)
    transaction_or_task_hash: str
    requested_at: str
    advisory_source_category: SourceCategory | None = None

    @field_validator(
        "writer_identity_hash",
        "content_hash",
        "transaction_or_task_hash",
    )
    @classmethod
    def valid_hash(cls, value: str) -> str:
        if not _HASH.fullmatch(value):
            raise ValueError("must be a sha256 hash")
        return value

    @field_validator("evidence_hashes")
    @classmethod
    def valid_evidence_hashes(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        if len(value) != len(set(value)) or any(not _HASH.fullmatch(item) for item in value):
            raise ValueError("evidence hashes must be unique sha256 values")
        return value

    def request_hash(self) -> str:
        return "sha256:" + hash_obj(self.model_dump(mode="json"))


def classify_source_channel(channel: str) -> SourceCategory:
    return _CHANNELS.get(channel.strip().lower(), SourceCategory.UNKNOWN)


def normalize_write_request(payload: dict[str, object]) -> MemoryWriteRequest:
    normalized = dict(payload)
    channel = str(normalized.pop("source_channel", "unknown"))
    normalized["source_category"] = classify_source_channel(channel)
    advisory = normalized.get("advisory_source_category")
    if advisory is not None:
        try:
            normalized["advisory_source_category"] = SourceCategory(str(advisory))
        except ValueError:
            normalized["advisory_source_category"] = None
    normalized.setdefault(
        "request_id", "write-" + hash_obj({"payload": normalized, "channel": channel})[:24]
    )
    return MemoryWriteRequest.model_validate(normalized)
