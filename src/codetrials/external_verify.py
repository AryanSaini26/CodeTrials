"""Standalone external verifier CLI for CodeTrials standard artifacts."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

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
    return verify_standard_record(path)
