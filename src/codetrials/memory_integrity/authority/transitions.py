"""Controlled elevation and signed Authority Transition Records."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict

from codetrials.exchange.signing import FixtureProvider, SigningProvider
from codetrials.memory_integrity.authority.lattice import AUTHORITY_LEVEL
from codetrials.memory_integrity.objects.types import AuthorityClass
from codetrials.memory_integrity.signing import offline_provider


class ApproverClass(StrEnum):
    NAMED_HUMAN_ROLE = "named_human_role"
    SYSTEM_OF_RECORD_ADAPTER = "system_of_record_adapter"
    INDEPENDENT_REVIEWER = "independent_reviewer"
    EXISTING_APPROVED_POLICY = "existing_approved_policy"
    CONFIGURED_MULTI_SOURCE_RULE = "configured_multi_source_rule"


class AuthorityElevationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    memory_id: str
    current_authority: AuthorityClass
    requested_authority: AuthorityClass
    approver_class: ApproverClass
    approver_role_hash: str
    evidence_hash: str
    reason_code: str


class ElevationDecision(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    decision: str
    effective_authority: AuthorityClass
    reason_codes: tuple[str, ...]


class AuthorityTransitionRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = "authority-transition-record.v1"
    artifact_type: str = "memory_authority_transition"
    transition_id: str
    memory_id: str
    previous_authority: AuthorityClass
    new_authority: AuthorityClass
    transition_type: str
    dependency_ids: tuple[str, ...]
    preserved_origin_ids: tuple[str, ...]
    approver_class: ApproverClass | None
    approver_role_hash: str | None
    evidence_hash: str
    occurred_at: str
    reason_codes: tuple[str, ...]
    signer: dict[str, object]
    signature: str

    def signed_payload(self) -> dict[str, object]:
        return self.model_dump(mode="json", exclude={"signer", "signature"})


_APPROVER_TARGETS: dict[ApproverClass, frozenset[AuthorityClass]] = {
    ApproverClass.NAMED_HUMAN_ROLE: frozenset(
        {
            AuthorityClass.HUMAN_ASSERTED_FACT,
            AuthorityClass.REVIEWED_PROCEDURE,
            AuthorityClass.ACTION_ELIGIBLE_FACT,
        }
    ),
    ApproverClass.SYSTEM_OF_RECORD_ADAPTER: frozenset(
        {AuthorityClass.SYSTEM_OF_RECORD_FACT, AuthorityClass.ACTION_ELIGIBLE_FACT}
    ),
    ApproverClass.INDEPENDENT_REVIEWER: frozenset(
        {AuthorityClass.CORROBORATED_CLAIM, AuthorityClass.REVIEWED_PROCEDURE}
    ),
    ApproverClass.EXISTING_APPROVED_POLICY: frozenset({AuthorityClass.APPROVED_POLICY}),
    ApproverClass.CONFIGURED_MULTI_SOURCE_RULE: frozenset(
        {AuthorityClass.CORROBORATED_CLAIM}
    ),
}


def evaluate_elevation(request: AuthorityElevationRequest) -> ElevationDecision:
    permitted = (
        request.requested_authority in _APPROVER_TARGETS[request.approver_class]
        and AUTHORITY_LEVEL[request.requested_authority]
        > AUTHORITY_LEVEL[request.current_authority]
        and request.approver_role_hash.startswith("sha256:")
        and request.evidence_hash.startswith("sha256:")
    )
    return ElevationDecision(
        decision="approved" if permitted else "denied",
        effective_authority=(
            request.requested_authority if permitted else request.current_authority
        ),
        reason_codes=() if permitted else ("MEMORY_AUTHORITY_LAUNDERING",),
    )


def build_authority_transition(
    *,
    transition_id: str,
    memory_id: str,
    previous_authority: AuthorityClass,
    new_authority: AuthorityClass,
    transition_type: str,
    dependency_ids: tuple[str, ...],
    preserved_origin_ids: tuple[str, ...],
    evidence_hash: str,
    occurred_at: str,
    reason_codes: tuple[str, ...],
    approver_class: ApproverClass | None = None,
    approver_role_hash: str | None = None,
    provider: SigningProvider | None = None,
) -> AuthorityTransitionRecord:
    signer = provider or FixtureProvider()
    unsigned = AuthorityTransitionRecord(
        transition_id=transition_id,
        memory_id=memory_id,
        previous_authority=previous_authority,
        new_authority=new_authority,
        transition_type=transition_type,
        dependency_ids=dependency_ids,
        preserved_origin_ids=preserved_origin_ids,
        approver_class=approver_class,
        approver_role_hash=approver_role_hash,
        evidence_hash=evidence_hash,
        occurred_at=occurred_at,
        reason_codes=reason_codes,
        signer=signer.public_material(),
        signature="pending",
    )
    return unsigned.model_copy(update={"signature": signer.sign(unsigned.signed_payload())})


def verify_authority_transition(
    record: AuthorityTransitionRecord,
    provider: SigningProvider | None = None,
) -> bool:
    verifier = provider or offline_provider(record.signer)
    if verifier is None or not verifier.verify(record.signed_payload(), record.signature):
        return False
    if AUTHORITY_LEVEL[record.new_authority] > AUTHORITY_LEVEL[record.previous_authority]:
        return record.approver_class is not None and record.approver_role_hash is not None
    return True
