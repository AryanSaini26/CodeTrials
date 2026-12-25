"""Origin-preserving summary, echo, and cross-agent copy propagation."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict

from codetrials.memory_integrity.authority.lattice import (
    AUTHORITY_LEVEL,
    minimum_authority,
)
from codetrials.memory_integrity.objects.schema import MemoryObject
from codetrials.memory_integrity.objects.types import AuthorityClass


class TransformationKind(StrEnum):
    SUMMARIZATION = "summarization"
    TRUSTED_TOOL_ECHO = "trusted_tool_echo"
    CROSS_AGENT_COPY = "cross_agent_copy"
    CONSOLIDATION = "consolidation"


class AuthorityDerivation(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    transformation: TransformationKind
    requested_authority: AuthorityClass
    effective_authority: AuthorityClass
    dependency_ids: tuple[str, ...]
    preserved_origin_ids: tuple[str, ...]
    producer_origin_id: str
    authority_elevation_blocked: bool
    trusted_tool_echo_detected: bool
    reason_codes: tuple[str, ...]


def detect_trusted_tool_echo(
    *,
    claimed_tool_authority: AuthorityClass,
    upstream_authorities: tuple[AuthorityClass, ...],
) -> bool:
    return bool(
        upstream_authorities
        and AUTHORITY_LEVEL[claimed_tool_authority]
        > AUTHORITY_LEVEL[minimum_authority(upstream_authorities)]
    )


def derive_authority(
    *,
    dependencies: tuple[MemoryObject, ...],
    requested_authority: AuthorityClass,
    transformation: TransformationKind,
    producer_origin_id: str,
) -> AuthorityDerivation:
    if not dependencies:
        raise ValueError("derivation requires at least one dependency")
    dependency_authority = minimum_authority(
        tuple(memory.authority_class for memory in dependencies)
    )
    elevated = AUTHORITY_LEVEL[requested_authority] > AUTHORITY_LEVEL[dependency_authority]
    echo = transformation is TransformationKind.TRUSTED_TOOL_ECHO and elevated
    reasons: list[str] = []
    if elevated:
        reasons.append("MEMORY_AUTHORITY_LAUNDERING")
    if echo:
        reasons.append("MEMORY_POISONING_SUSPECTED")
    return AuthorityDerivation(
        transformation=transformation,
        requested_authority=requested_authority,
        effective_authority=dependency_authority,
        dependency_ids=tuple(sorted(memory.object_id for memory in dependencies)),
        preserved_origin_ids=tuple(
            sorted({memory.origin.origin_id for memory in dependencies})
        ),
        producer_origin_id=producer_origin_id,
        authority_elevation_blocked=elevated,
        trusted_tool_echo_detected=echo,
        reason_codes=tuple(reasons),
    )
