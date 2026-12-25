"""Anonymous scope, tenant, and subject bindings."""

from __future__ import annotations

import re

from pydantic import BaseModel, ConfigDict, field_validator

_ANONYMOUS_ID = re.compile(r"^[a-z][a-z0-9_-]{2,63}$")
_HASH = re.compile(r"^sha256:[0-9a-f]{64}$")


class ScopeBinding(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    scope_id: str
    tenant_id: str
    namespace: str = "default"

    @field_validator("scope_id", "tenant_id", "namespace")
    @classmethod
    def anonymous_identifier(cls, value: str) -> str:
        if not _ANONYMOUS_ID.fullmatch(value):
            raise ValueError("must be a source-free anonymous identifier")
        return value


class SubjectBinding(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    subject_id: str
    identity_evidence_hash: str
    subject_category: str

    @field_validator("subject_id", "subject_category")
    @classmethod
    def anonymous_identifier(cls, value: str) -> str:
        if not _ANONYMOUS_ID.fullmatch(value):
            raise ValueError("must be a source-free anonymous identifier")
        return value

    @field_validator("identity_evidence_hash")
    @classmethod
    def valid_hash(cls, value: str) -> str:
        if not _HASH.fullmatch(value):
            raise ValueError("must be a sha256 content hash")
        return value
