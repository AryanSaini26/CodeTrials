"""Offline verifier for portable Operational Twin artifacts."""

from __future__ import annotations

from typing import cast

from pydantic import ValidationError

from codetrials.exchange.common import hash_obj
from codetrials.exchange.signing import FixtureProvider
from codetrials.standard import StandardVerifierResult
from codetrials.twin.backends.base import BackendResult
from codetrials.twin.calibration import CalibrationRecord
from codetrials.twin.conformance import SignedConformanceRecord, verify_conformance_record
from codetrials.twin.counterexamples import CounterexampleRecord
from codetrials.twin.envelope import OperationalEnvelope, verify_operational_envelope
from codetrials.twin.ir.schema import OperationalTwinIR, validate_ir
from codetrials.twin.privacy import assert_public_artifact
from codetrials.twin.properties.schema import (
    PropertyBundle,
    PropertySpecification,
)
from codetrials.twin.properties.validation import validate_property_bundle


def is_twin_payload(payload: dict[str, object]) -> bool:
    artifact_type = str(payload.get("artifact_type", ""))
    return (
        artifact_type.startswith(("counterexample_", "verified_operational_", "twin_"))
        or payload.get("schema_version") == "5.0"
        or ("verification_status" in payload and "backend" in payload)
        or "property_id" in payload
    )


def verify_twin_payload(payload: dict[str, object]) -> StandardVerifierResult:
    try:
        assert_public_artifact(payload, source="twin-verifier-input")
        return _verify_known(payload)
    except (ValidationError, ValueError, TypeError) as error:
        return StandardVerifierResult(
            artifact_type=str(payload.get("artifact_type", "operational_twin_artifact")),
            ok=False,
            summary="Operational Twin artifact verification failed",
            details=(str(error),),
        )


def _verify_known(payload: dict[str, object]) -> StandardVerifierResult:
    artifact_type = str(payload.get("artifact_type", ""))
    if payload.get("ir_version") == "1" and payload.get("schema_version") == "5.0":
        model = OperationalTwinIR.model_validate(payload)
        errors = validate_ir(model)
        return _result("operational_twin_model", not errors, errors)
    if "profile" in payload and "properties" in payload:
        bundle = PropertyBundle.model_validate(payload)
        errors = validate_property_bundle(bundle)
        return _result("property_bundle", not errors, errors)
    if "property_id" in payload:
        PropertySpecification.model_validate(payload)
        return _result("property_specification", True)
    if artifact_type == "counterexample_record":
        CounterexampleRecord.model_validate(payload)
        return _result("counterexample_record", True)
    if "backend" in payload and "verification_status" in payload:
        BackendResult.model_validate(payload)
        return _result("backend_verification_result", True)
    if artifact_type == "verified_operational_envelope":
        envelope = OperationalEnvelope.model_validate(payload)
        verification = verify_operational_envelope(
            envelope,
            FixtureProvider(),
            now=envelope.issued_at,
        )
        return _result(
            "verified_operational_envelope",
            verification.valid,
            verification.reason_codes,
        )
    if artifact_type == "twin_conformance_record":
        record = SignedConformanceRecord.model_validate(payload)
        valid = verify_conformance_record(record, FixtureProvider())
        return _result("twin_conformance_record", valid)
    if artifact_type == "twin_calibration_record":
        record = CalibrationRecord.model_validate(payload)
        expected = hash_obj({
            "model_hash": record.model_hash,
            "report": record.report.model_dump(mode="json"),
            "observed_at": record.observed_at,
        })
        return _result(
            "twin_calibration_record",
            expected == record.calibration_hash,
            (() if expected == record.calibration_hash else ("hash_mismatch",)),
        )
    return StandardVerifierResult(
        artifact_type="unrecognized_twin_artifact",
        ok=False,
        summary="unrecognized Operational Twin artifact",
    )


def _result(
    artifact_type: str,
    ok: bool,
    details: tuple[str, ...] = (),
) -> StandardVerifierResult:
    return StandardVerifierResult(
        artifact_type=artifact_type,
        ok=ok,
        summary=(
            "Operational Twin artifact VERIFIED"
            if ok
            else "Operational Twin artifact FAILED"
        ),
        details=tuple(str(item) for item in cast("tuple[object, ...]", details)),
    )
