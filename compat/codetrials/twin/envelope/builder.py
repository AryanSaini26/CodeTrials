"""Deterministic Operational Envelope construction and signing."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from codetrials.exchange.common import hash_obj
from codetrials.exchange.signing import FixtureProvider, SigningProvider
from codetrials.twin.envelope.schema import (
    OperationalEnvelope,
    VerificationBackendBinding,
)


class OperationalEnvelopeBuildRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    model_hash: str
    snapshot_category: str
    snapshot_hash: str
    property_hashes: tuple[str, ...]
    assumptions: tuple[str, ...] = ()
    bounds: dict[str, int]
    transaction_plan_hash: str
    participant_contract_hashes: tuple[str, ...]
    authority_hash: str
    policy_hash: str
    verification_backends: tuple[VerificationBackendBinding, ...]
    required_runtime_guards: tuple[str, ...] = ()
    required_approvals: tuple[str, ...] = ()
    attested_runtime_identity_hash: str = ""
    issued_at: str
    expires_at: str
    limitations: tuple[str, ...] = ()


def build_operational_envelope(
    request: OperationalEnvelopeBuildRequest,
    provider: SigningProvider | None = None,
) -> OperationalEnvelope:
    signer = provider or FixtureProvider()
    normalized = request.model_copy(
        update={
            "property_hashes": tuple(sorted(set(request.property_hashes))),
            "assumptions": tuple(sorted(set(request.assumptions))),
            "bounds": dict(sorted(request.bounds.items())),
            "participant_contract_hashes": tuple(
                sorted(set(request.participant_contract_hashes))
            ),
            "verification_backends": tuple(
                sorted(
                    request.verification_backends,
                    key=lambda item: (item.backend, item.result_hash),
                )
            ),
            "required_runtime_guards": tuple(
                sorted(set(request.required_runtime_guards))
            ),
            "required_approvals": tuple(sorted(set(request.required_approvals))),
            "limitations": tuple(sorted(set(request.limitations))),
        }
    )
    draft = OperationalEnvelope(
        envelope_id="pending",
        envelope_hash="pending",
        signer=signer.public_material(),
        signature="pending",
        **normalized.model_dump(),
    )
    envelope_hash = hash_obj(draft.binding_payload())
    unsigned = draft.model_copy(
        update={
            "envelope_id": f"operational-envelope-{envelope_hash[:24]}",
            "envelope_hash": envelope_hash,
        }
    )
    return unsigned.model_copy(
        update={"signature": signer.sign(unsigned.signed_payload())}
    )
