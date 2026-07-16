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
) -> None:
    """Verify an ACV package or related portable evidence artifact."""
    if artifact is None:
        return
    result = _verify_artifact(artifact)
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


def _verify_artifact(path: Path) -> StandardVerifierResult:
    suffixes = "".join(path.suffixes).lower()
    name = path.name.lower()
    if suffixes.endswith(".zip"):
        return verify_standard_evidence(path)
    if "ai-sbom" in name:
        return verify_standard_ai_sbom(path)
    if "attestation" in name:
        return verify_standard_attestation(path)
    contract = _verify_contract_proof(path)
    if contract is not None:
        return contract
    exchange = _verify_exchange_artifact(path)
    if exchange is not None:
        return exchange
    return verify_standard_record(path)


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
