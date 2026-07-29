"""Fail-closed execution-gate policy for Operational Envelopes."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict

from codetrials.exchange.signing import SigningProvider
from codetrials.twin.envelope import (
    EnvelopeBindingContext,
    OperationalEnvelope,
    envelope_invalidation_reasons,
    verify_operational_envelope,
)


class GateDecision(StrEnum):
    VERIFIED_FOR_EXECUTION = "verified_for_execution"
    VERIFIED_WITH_RUNTIME_GUARDS = "verified_with_runtime_guards"
    HUMAN_APPROVAL_REQUIRED = "human_approval_required"
    BLOCKED = "blocked"
    INCONCLUSIVE = "inconclusive"
    ENVELOPE_STALE = "envelope_stale"


class GateEvaluation(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    decision: GateDecision
    reason_codes: tuple[str, ...]
    envelope_hash: str
    required_runtime_guards: tuple[str, ...]
    missing_approvals: tuple[str, ...]


_BLOCKING_STATUSES = {"counterexample_found", "backend_failure", "invalid_model"}
_ACCEPTABLE_STATUSES = {
    "proved",
    "state_space_exhausted",
    "no_counterexample_within_bound",
}


def evaluate_verification_gate(
    envelope: OperationalEnvelope,
    provider: SigningProvider,
    context: EnvelopeBindingContext,
    *,
    now: str,
    active_runtime_guards: tuple[str, ...] = (),
    approval_refs: tuple[str, ...] = (),
) -> GateEvaluation:
    verification = verify_operational_envelope(envelope, provider, now=now)
    if verification.status == "stale":
        return GateEvaluation(
            decision=GateDecision.ENVELOPE_STALE,
            reason_codes=verification.reason_codes,
            envelope_hash=envelope.envelope_hash,
            required_runtime_guards=envelope.required_runtime_guards,
            missing_approvals=(),
        )
    if not verification.valid:
        return GateEvaluation(
            decision=GateDecision.BLOCKED,
            reason_codes=verification.reason_codes,
            envelope_hash=envelope.envelope_hash,
            required_runtime_guards=envelope.required_runtime_guards,
            missing_approvals=(),
        )
    invalidation = envelope_invalidation_reasons(envelope, context)
    if invalidation:
        return GateEvaluation(
            decision=GateDecision.ENVELOPE_STALE,
            reason_codes=invalidation,
            envelope_hash=envelope.envelope_hash,
            required_runtime_guards=envelope.required_runtime_guards,
            missing_approvals=(),
        )
    statuses = {
        result.verification_status for result in envelope.verification_backends
    }
    if statuses & _BLOCKING_STATUSES:
        decision = GateDecision.BLOCKED
        reasons = ("TWIN_VERIFICATION_COUNTEREXAMPLE_OR_FAILURE",)
    elif not statuses or not statuses <= _ACCEPTABLE_STATUSES:
        decision = GateDecision.INCONCLUSIVE
        reasons = ("TWIN_VERIFICATION_INCONCLUSIVE",)
    else:
        missing_approvals = tuple(
            sorted(set(envelope.required_approvals) - set(approval_refs))
        )
        if missing_approvals:
            return GateEvaluation(
                decision=GateDecision.HUMAN_APPROVAL_REQUIRED,
                reason_codes=("TWIN_REQUIRED_APPROVAL_MISSING",),
                envelope_hash=envelope.envelope_hash,
                required_runtime_guards=envelope.required_runtime_guards,
                missing_approvals=missing_approvals,
            )
        missing_guards = set(envelope.required_runtime_guards) - set(
            active_runtime_guards
        )
        if missing_guards:
            decision = GateDecision.BLOCKED
            reasons = ("TWIN_REQUIRED_RUNTIME_GUARD_MISSING",)
        elif envelope.required_runtime_guards:
            decision = GateDecision.VERIFIED_WITH_RUNTIME_GUARDS
            reasons = ("TWIN_VERIFIED_WITH_RUNTIME_GUARDS",)
        else:
            decision = GateDecision.VERIFIED_FOR_EXECUTION
            reasons = ("TWIN_VERIFIED_FOR_EXECUTION",)
    return GateEvaluation(
        decision=decision,
        reason_codes=reasons,
        envelope_hash=envelope.envelope_hash,
        required_runtime_guards=envelope.required_runtime_guards,
        missing_approvals=(),
    )
