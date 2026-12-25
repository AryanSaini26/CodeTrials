"""Standalone external verifier CLI for CodeTrials standard artifacts."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated, cast

import typer

from codetrials.standard import (
    StandardVerifierResult,
    verify_standard_ai_sbom,
    verify_standard_attestation,
    verify_standard_evidence,
    verify_standard_record,
)

app = typer.Typer(
    name="codetrials-verify",
    help="Offline verifier for CodeTrials Agent Change Verification artifacts.",
    no_args_is_help=True,
)


@app.callback(invoke_without_command=True)
def verify(
    artifact: Annotated[
        Path | None,
        typer.Argument(exists=True, dir_okay=False, readable=True, help="Artifact to verify."),
    ] = None,
    public_key: Annotated[
        str | None,
        typer.Option("--public-key", help="Ed25519 public key (hex) for offline signature verify."),
    ] = None,
) -> None:
    """Verify an ACV package or related portable evidence artifact (offline, no server/secret)."""
    if artifact is None:
        return
    result = _verify_artifact(artifact, public_key=public_key)
    status = "VERIFIED" if result.ok else "FAILED"
    typer.echo(f"CodeTrials ACV Package: {status}")
    typer.echo(f"Artifact type: {result.artifact_type}")
    typer.echo(result.summary)
    if result.details:
        typer.echo("Details:")
        for detail in result.details:
            typer.echo(f"- {detail}")
    if not result.ok:
        raise typer.Exit(code=1)


def _verify_artifact(path: Path, *, public_key: str | None = None) -> StandardVerifierResult:
    suffixes = "".join(path.suffixes).lower()
    name = path.name.lower()
    if suffixes.endswith(".zip"):
        return verify_standard_evidence(path)
    vector = _verify_attestation_golden_vector(path)
    if vector is not None:
        return vector
    twin_vector = _verify_twin_golden_vector(path)
    if twin_vector is not None:
        return twin_vector
    memory_vector = _verify_memory_golden_vector(path)
    if memory_vector is not None:
        return memory_vector
    memory = _verify_memory_artifact(path)
    if memory is not None:
        return memory
    twin = _verify_twin_artifact(path)
    if twin is not None:
        return twin
    transaction = _verify_v49_transaction_artifact(path)
    if transaction is not None:
        return transaction
    attestation = _verify_v48_attestation_artifact(path)
    if attestation is not None:
        return attestation
    if "ai-sbom" in name:
        return verify_standard_ai_sbom(path)
    if "attestation" in name:
        return verify_standard_attestation(path)
    envelope_v2 = _verify_envelope_v2(path, public_key)
    if envelope_v2 is not None:
        return envelope_v2
    signal = _verify_signal_artifact(path, public_key)
    if signal is not None:
        return signal
    contract = _verify_contract_proof(path)
    if contract is not None:
        return contract
    underwriting = _verify_v47_underwriting_artifact(path)
    if underwriting is not None:
        return underwriting
    auditops = _verify_auditops_artifact(path)
    if auditops is not None:
        return auditops
    exchange = _verify_exchange_artifact(path)
    if exchange is not None:
        return exchange
    return verify_standard_record(path)


def _verify_memory_artifact(path: Path) -> StandardVerifierResult | None:
    """Offline-verify every portable signed v5.1 Memory Integrity record."""
    import json

    from codetrials.memory_integrity.verifier import (
        supported_artifact_types,
        verify_memory_payload,
    )

    try:
        payload: object = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(payload, dict):
        return None
    data = cast("dict[str, object]", payload)
    if data.get("artifact_type") not in supported_artifact_types():
        return None
    return verify_memory_payload(data)


def _verify_v49_transaction_artifact(path: Path) -> StandardVerifierResult | None:
    """Offline-verify native v4.9 transaction artifacts."""
    import json

    from codetrials.transactions.verifier import verify_transaction_payload

    try:
        payload: object = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(payload, dict):
        return None
    return verify_transaction_payload(cast("dict[str, object]", payload))


def _verify_v48_attestation_artifact(path: Path) -> StandardVerifierResult | None:
    """Offline-verify native v4.8 attestation artifacts."""
    import json

    from codetrials.attestation.verifier import verify_attestation_payload

    try:
        payload: object = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(payload, dict):
        return None
    return verify_attestation_payload(cast("dict[str, object]", payload))


def _verify_attestation_golden_vector(
    path: Path,
) -> StandardVerifierResult | None:
    """Verify the cross-language v4.8 runtime-binding vector offline."""
    import json

    from codetrials.attestation.conformance.golden import verify_golden_vector

    try:
        payload: object = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(payload, dict):
        return None
    data = cast("dict[str, object]", payload)
    if data.get("artifact_type") != "codetrials-attestation-golden-vector":
        return None
    ok = verify_golden_vector(data)
    return StandardVerifierResult(
        ok=ok,
        artifact_type="codetrials-attestation-golden-vector",
        summary=(
            "Attestation golden vector VERIFIED"
            if ok
            else "Attestation golden vector FAILED"
        ),
        details=(
            f"vector_id: {data.get('vector_id', 'unknown')}",
            "source-free: canonical SHA-256 runtime binding checked offline",
        ),
    )


def _verify_twin_golden_vector(path: Path) -> StandardVerifierResult | None:
    """Verify the cross-language v5.0 Operational Twin vector offline."""
    import json

    from codetrials.twin.assurance.golden import verify_golden_vector

    try:
        payload: object = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(payload, dict):
        return None
    data = cast("dict[str, object]", payload)
    if data.get("artifact_type") != "codetrials-twin-golden-vector":
        return None
    ok = verify_golden_vector(data)
    return StandardVerifierResult(
        ok=ok,
        artifact_type="codetrials-twin-golden-vector",
        summary=(
            "Operational Twin golden vector VERIFIED"
            if ok
            else "Operational Twin golden vector FAILED"
        ),
        details=(
            f"vector_id: {data.get('vector_id', 'unknown')}",
            "source-free canonical SHA-256 binding checked offline",
        ),
    )


def _verify_memory_golden_vector(path: Path) -> StandardVerifierResult | None:
    """Verify the cross-language v5.1 Memory Integrity vector offline."""
    import json

    from codetrials.memory_integrity.assurance import verify_golden_vector

    try:
        payload: object = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(payload, dict):
        return None
    data = cast("dict[str, object]", payload)
    if data.get("artifact_type") != "codetrials-memory-golden-vector":
        return None
    ok = verify_golden_vector(data)
    return StandardVerifierResult(
        ok=ok,
        artifact_type="codetrials-memory-golden-vector",
        summary="Memory Integrity golden vector VERIFIED" if ok else "Memory vector FAILED",
        details=(
            f"vector_id: {data.get('vector_id', 'unknown')}",
            "source-free canonical SHA-256 memory binding checked offline",
        ),
    )


def _verify_twin_artifact(path: Path) -> StandardVerifierResult | None:
    """Offline-verify native v5.0 Operational Twin artifacts."""
    import json

    from codetrials.twin.verifier import is_twin_payload, verify_twin_payload

    try:
        payload: object = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(payload, dict):
        return None
    data = cast("dict[str, object]", payload)
    if not is_twin_payload(data):
        return None
    return verify_twin_payload(data)


def _verify_envelope_v2(path: Path, public_key: str | None) -> StandardVerifierResult | None:
    """Offline-verify an Envelope v2 artifact (passport/receipt/revocation/evidence-manifest)."""
    import json

    from codetrials.exchange import envelope
    from codetrials.exchange.signing import verifier_from_public_hex

    try:
        payload: object = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not envelope.is_envelope(payload):
        return None
    data = cast("dict[str, object]", payload)
    payload_type = str(data.get("payload_type", "unknown"))
    artifact_type = f"codetrials-exchange-{payload_type.replace('_', '-')}"
    if not public_key:
        return StandardVerifierResult(
            ok=False,
            artifact_type=artifact_type,
            summary="Envelope v2 recognized; supply --public-key <hex> to verify offline",
            details=(
                f"payload_type: {payload_type}",
                "signature not checked: no public key provided",
                "source-free: verifies with the issuer's public key only; no server or secret"),
        )
    try:
        verifier = verifier_from_public_hex(public_key)
    except ValueError:
        return StandardVerifierResult(
            ok=False, artifact_type=artifact_type,
            summary="Invalid public key", details=("public key must be 32-byte hex",))
    ok = envelope.verify_envelope(payload, verifier)
    return StandardVerifierResult(
        ok=ok,
        artifact_type=artifact_type,
        summary=(f"{payload_type} envelope VERIFIED" if ok else f"{payload_type} envelope FAILED"),
        details=(
            f"payload_type: {payload_type}",
            f"key_id: {data.get('key_id', 'unknown')}",
            "source-free: verified offline with the issuer's public key only"),
    )


def _verify_exchange_artifact(path: Path) -> StandardVerifierResult | None:
    """Offline-verify a federated exchange artifact (trust bundle or cross-org proof)."""
    import json

    from codetrials.exchange.federation import (
        is_exchange_proof,
        verify_assurance_proof,
        verify_trust_bundle,
    )

    try:
        payload: object = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(payload, dict):
        return None
    data: dict[str, object] = cast("dict[str, object]", payload)
    if not is_exchange_proof(data):
        return None
    if "trust_bundle_hash" in data:
        ok = verify_trust_bundle(data)
        issuers = data.get("issuers")
        count = len(cast("list[object]", issuers)) if isinstance(issuers, list) else 0
        return StandardVerifierResult(
            ok=ok,
            artifact_type="codetrials-exchange-trust-bundle",
            summary=("Federated trust bundle VERIFIED" if ok
                     else "Federated trust bundle FAILED"),
            details=(
                f"issuers: {count}",
                "source-free: signed over issuer fingerprints and tiers; no names or secrets"),
        )
    audience = str(data.get("relying_audience", ""))
    result = verify_assurance_proof(data, trust_bundle=None, relying_audience=audience)
    signature_ok = result.proof_status != "tampered"
    return StandardVerifierResult(
        ok=signature_ok,
        artifact_type="codetrials-exchange-assurance-proof",
        summary=("Cross-org assurance proof signature VERIFIED" if signature_ok
                 else "Cross-org assurance proof FAILED"),
        details=(
            f"decision: {result.decision}",
            "issuer trust requires the relying party's own trust bundle",
            "source-free: signed over hashes, buckets, and decision only"),
    )


def _verify_contract_proof(path: Path) -> StandardVerifierResult | None:
    """Offline-verify an assurance contract proof (no server, checkout, or network)."""
    import json

    from codetrials.contracts.proof import is_contract_proof, verify_proof

    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not is_contract_proof(payload):
        return None
    ok = verify_proof(payload)
    status = "unknown"
    if isinstance(payload, dict):
        status = str(cast("dict[str, object]", payload).get("contract_status", "unknown"))
    return StandardVerifierResult(
        ok=ok,
        artifact_type="codetrials-assurance-contract-proof",
        summary=("Assurance contract proof VERIFIED" if ok
                 else "Assurance contract proof FAILED"),
        details=(
            f"contract_status: {status}",
            "source-free: signed over artifact hashes only; no source, names, or secrets"),
    )


def _verify_auditops_artifact(path: Path) -> StandardVerifierResult | None:
    """Offline-verify source-free AuditOps v4.6 artifacts."""
    import json

    from codetrials.auditops.capabilities import CapabilityScope
    from codetrials.auditops.capabilities.model import signed_scope_record
    from codetrials.auditops.execution import ExecutionRun
    from codetrials.auditops.records import verify_technical_testing_record
    from codetrials.auditops.records.workflow import (
        RECORD_ARTIFACT_TYPE,
        BuyerTestingSummary,
    )
    from codetrials.auditops.review import verify_reviewer_judgment
    from codetrials.auditops.underwriting import verify_underwriting_evidence_package
    from codetrials.exchange.common import hash_obj

    try:
        payload: object = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(payload, dict):
        return None
    data = cast("dict[str, object]", payload)
    if data.get("record_type") == "auditops_scope_record":
        scope = data.get("scope")
        ok = False
        if isinstance(scope, dict):
            try:
                rebuilt = signed_scope_record(CapabilityScope.model_validate(scope))
                ok = data.get("scope_hash") == rebuilt.get("scope_hash") and bool(
                    data.get("signature_valid")
                )
            except ValueError:
                ok = False
        return StandardVerifierResult(
            ok=ok,
            artifact_type="codetrials-auditops-scope-record",
            summary=("AuditOps scope record VERIFIED" if ok else "AuditOps scope record FAILED"),
            details=(
                f"scope_version: {data.get('scope_version', 'unknown')}",
                "source-free: verifies scope hash and fixture/dev signature marker only",
            ),
        )
    if {"integrity_proof_hash", "result_hash", "provenance"} <= set(data):
        try:
            run = ExecutionRun.model_validate(data)
            result_hash = hash_obj([
                _stable_dict(result.to_public_dict()) for result in run.results
            ])
            proof_hash = hash_obj(
                {
                    "plan_hash": run.plan_hash,
                    "provenance": _stable_dict(run.provenance.to_public_dict()),
                    "result_hash": result_hash,
                    "mode": run.mode,
                }
            )
            ok = run.result_hash == result_hash and run.integrity_proof_hash == proof_hash
        except ValueError:
            ok = False
        return StandardVerifierResult(
            ok=ok,
            artifact_type="codetrials-auditops-execution-proof",
            summary=(
                "AuditOps execution proof VERIFIED"
                if ok
                else "AuditOps execution proof FAILED"
            ),
            details=(
                f"run_id: {data.get('run_id', 'unknown')}",
                "source-free: verifies normalized result hash and environment proof hash",
            ),
        )
    if {"action_id", "action_hash", "action_signature"} <= set(data):
        ok = verify_reviewer_judgment(data)
        return StandardVerifierResult(
            ok=ok,
            artifact_type="codetrials-auditops-reviewer-action",
            summary=(
                "AuditOps reviewer action VERIFIED"
                if ok
                else "AuditOps reviewer action FAILED"
            ),
            details=(
                f"action_id: {data.get('action_id', 'unknown')}",
                "source-free: verifies immutable reviewer action hash/signature",
            ),
        )
    if data.get("artifact_type") != RECORD_ARTIFACT_TYPE:
        if {"summary_id", "summary_hash", "record_id"} <= set(data):
            try:
                BuyerTestingSummary.model_validate(data)
                ok = True
            except ValueError:
                ok = False
            return StandardVerifierResult(
                ok=ok,
                artifact_type="codetrials-auditops-buyer-summary",
                summary=(
                    "AuditOps buyer summary recognized"
                    if ok
                    else "AuditOps buyer summary FAILED"
                ),
                details=(
                    f"record_id: {data.get('record_id', 'unknown')}",
                    (
                        "source-free: recognized buyer-facing summary; "
                        "verify the linked record separately"
                    ),
                ),
            )
        if {"package_id", "package_hash", "package_signature"} <= set(data):
            ok = verify_underwriting_evidence_package(data)
            return StandardVerifierResult(
                ok=ok,
                artifact_type="codetrials-auditops-underwriting-evidence-package",
                summary=(
                    "AuditOps underwriting evidence package VERIFIED"
                    if ok
                    else "AuditOps underwriting evidence package FAILED"
                ),
                details=(
                    f"package_id: {data.get('package_id', 'unknown')}",
                    "technical facts only; no insurance decision is made",
                ),
            )
        return None
    ok = verify_technical_testing_record(data)
    return StandardVerifierResult(
        ok=ok,
        artifact_type=RECORD_ARTIFACT_TYPE,
        summary=(
            "AuditOps Technical Testing Record VERIFIED"
            if ok
            else "AuditOps Technical Testing Record FAILED"
        ),
        details=(
            f"record_id: {data.get('record_id', 'unknown')}",
            "source-free: verifies hashes and signature only; no source or private evidence",
        ),
    )


def _verify_v47_underwriting_artifact(path: Path) -> StandardVerifierResult | None:
    """Offline-verify source-free v4.7 underwriting artifacts."""
    import json

    from codetrials.underwriting.verifier import verify_underwriting_artifact

    try:
        payload: object = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(payload, dict):
        return None
    data = cast("dict[str, object]", payload)
    if data.get("schema_version") != "4.7":
        return None
    result = verify_underwriting_artifact(path)
    if result.artifact_type == "codetrials-underwriting-unknown":
        return None
    return StandardVerifierResult(
        ok=result.ok,
        artifact_type=result.artifact_type,
        summary=result.summary,
        details=tuple(result.details),
    )


def _stable_dict(payload: dict[str, object]) -> dict[str, object]:
    stable = dict(payload)
    stable.pop("generated_at", None)
    return stable


def _verify_signal_artifact(path: Path, public_key: str | None) -> StandardVerifierResult | None:
    """Offline-verify a v4.4 signal artifact: SET, response receipt, or signal proof."""
    import json

    text = path.read_text(encoding="utf-8").strip()
    # A compact SET is header.claims.signature (three base64url segments).
    if text.count(".") == 2 and "{" not in text:
        return _verify_signal_set(text, public_key)
    try:
        payload: object = json.loads(text)
    except (OSError, ValueError):
        return None
    if not isinstance(payload, dict):
        return None
    data = cast("dict[str, object]", payload)
    token_type = str(data.get("token_type", ""))
    if token_type == "codetrials-signal-response-receipt":
        return _verify_signal_signed(data, public_key, "codetrials-signal-response-receipt",
                                     "response receipt")
    if token_type == "codetrials-signal-exchange-proof":
        return _verify_signal_signed(data, public_key, "codetrials-signal-exchange-proof",
                                     "signal proof")
    return None


def _verify_signal_set(text: str, public_key: str | None) -> StandardVerifierResult:
    from codetrials.signals.set import token as set_token

    if not public_key:
        return StandardVerifierResult(
            ok=False, artifact_type="codetrials-signal-security-event-token",
            summary="Security Event Token recognized; supply --public-key <hex> to verify",
            details=("signature not checked: no public key provided",))
    from codetrials.exchange.signing import verifier_from_public_hex

    parts = set_token.parse_set(text)
    if parts is None:
        return StandardVerifierResult(
            ok=False, artifact_type="codetrials-signal-security-event-token",
            summary="Malformed Security Event Token", details=())
    try:
        verifier = verifier_from_public_hex(public_key)
    except ValueError:
        return StandardVerifierResult(
            ok=False, artifact_type="codetrials-signal-security-event-token",
            summary="Invalid public key", details=())
    ok = verifier.verify({"protected": parts.header_b64, "payload": parts.claims_b64},
                         parts.signature)
    return StandardVerifierResult(
        ok=ok, artifact_type="codetrials-signal-security-event-token",
        summary=("SET signature VERIFIED" if ok else "SET signature FAILED"),
        details=("source-free: verified offline with the issuer's public key only",))


def _verify_signal_signed(
    data: dict[str, object], public_key: str | None, token_type: str, label: str,
) -> StandardVerifierResult:
    artifact_type = f"codetrials-signal-{label.replace(' ', '-')}"
    if not public_key:
        return StandardVerifierResult(
            ok=False, artifact_type=artifact_type,
            summary=f"{label} recognized; supply --public-key <hex> to verify",
            details=(f"token_type: {token_type}",))
    from codetrials.exchange.signing import verifier_from_public_hex

    try:
        verifier = verifier_from_public_hex(public_key)
    except ValueError:
        return StandardVerifierResult(ok=False, artifact_type=artifact_type,
                                      summary="Invalid public key", details=())
    signature = data.get("signature")
    if not isinstance(signature, str):
        return StandardVerifierResult(ok=False, artifact_type=artifact_type,
                                      summary=f"{label} missing signature", details=())
    signed = {k: v for k, v in data.items() if k != "signature"}
    ok = verifier.verify(signed, signature)
    return StandardVerifierResult(
        ok=ok, artifact_type=artifact_type,
        summary=(f"{label} VERIFIED" if ok else f"{label} FAILED"),
        details=("source-free: verified offline with the public key only",))
