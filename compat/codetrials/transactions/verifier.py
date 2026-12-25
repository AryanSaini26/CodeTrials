"""Offline verification dispatch for native v4.9 transaction artifacts."""

from __future__ import annotations

from pydantic import ValidationError

from codetrials.exchange.signing import (
    FixtureProvider,
    SigningProvider,
    verifier_from_public_hex,
)
from codetrials.standard import StandardVerifierResult
from codetrials.transactions.compensation.receipts import (
    CompensationReceipt,
    verify_compensation_receipt,
)
from codetrials.transactions.intents import TransactionIntent, validate_intent
from codetrials.transactions.invariants.approval import TransactionApproval
from codetrials.transactions.participants import ParticipantCapabilityManifest
from codetrials.transactions.plans import FrozenTransactionPlan, verify_frozen_plan
from codetrials.transactions.receipts import (
    SignedTransactionReceipt,
    verify_transaction_receipt,
)
from codetrials.transactions.reconciliation.records import ReconciliationRecord


def verify_transaction_payload(
    payload: dict[str, object],
) -> StandardVerifierResult | None:
    try:
        if payload.get("artifact_type") == "frozen_transaction_plan":
            artifact = FrozenTransactionPlan.model_validate(payload)
            ok = verify_frozen_plan(artifact, _provider(artifact.signer))
            return _result("frozen_transaction_plan", ok, "signature and plan hash")
        if payload.get("artifact_type") == "compensation_receipt":
            artifact = CompensationReceipt.model_validate(payload)
            ok = verify_compensation_receipt(artifact, _provider(artifact.signer))
            return _result("compensation_receipt", ok, "signature")
        if payload.get("artifact_type") == "transaction_reconciliation_record":
            artifact = ReconciliationRecord.model_validate(payload)
            ok = _verify_signed(artifact, artifact.signer, artifact.signature)
            return _result("reconciliation_record", ok, "signature")
        if payload.get("receipt_type") in {
            "step_execution_receipt",
            "prepare_receipt",
            "commit_receipt",
            "transaction_outcome_receipt",
        }:
            artifact = SignedTransactionReceipt.model_validate(payload)
            ok = verify_transaction_receipt(artifact, _provider(artifact.signer))
            return _result(artifact.receipt_type, ok, "signature and evidence bindings")
        if "approval_id" in payload and "approver_hash" in payload:
            artifact = TransactionApproval.model_validate(payload)
            ok = _verify_signed(artifact, artifact.signer, artifact.signature)
            return _result("transaction_approval", ok, "signature")
        if "intent_id" in payload and "goal_category" in payload:
            artifact = TransactionIntent.model_validate(payload)
            return _result(
                "transaction_intent",
                validate_intent(artifact).valid,
                "schema and authority bounds",
            )
        if "participant_id" in payload and "operations" in payload:
            ParticipantCapabilityManifest.model_validate(payload)
            return _result(
                "participant_capability_manifest",
                True,
                "schema only; declarations remain untrusted until conformance",
            )
    except (TypeError, ValueError, ValidationError):
        return _result("transaction_artifact", False, "validation failed")
    return None


def _provider(material: dict[str, object]) -> SigningProvider:
    algorithm = material.get("algorithm")
    if algorithm == "fixture":
        return FixtureProvider(key_id_value=str(material.get("key_id", "fixture-key")))
    if algorithm == "ed25519" and isinstance(material.get("public_key_hex"), str):
        return verifier_from_public_hex(str(material["public_key_hex"]))
    raise ValueError("unsupported or non-portable transaction signer")


def _verify_signed(artifact: object, material: dict[str, object], signature: str) -> bool:
    signed_payload = getattr(artifact, "signed_payload", None)
    if not callable(signed_payload):
        return False
    return _provider(material).verify(signed_payload(), signature)


def _result(artifact_type: str, ok: bool, verification: str) -> StandardVerifierResult:
    return StandardVerifierResult(
        ok=ok,
        artifact_type=artifact_type,
        summary=f"{artifact_type} {'VERIFIED' if ok else 'FAILED'}",
        details=(
            "source-free native v4.9 transaction artifact",
            f"offline verification: {verification}",
        ),
    )
