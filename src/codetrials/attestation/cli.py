"""Typer commands for the v4.8 attestation workspace."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Annotated, Any, cast

import typer
import yaml
from rich.console import Console

from codetrials.attestation.appraisal import AppraisalPolicy, appraise_evidence
from codetrials.attestation.appraisal.models import RuntimeAttestationResult
from codetrials.attestation.identity import (
    AttestedWorkloadIdentity,
    IdentityRegistry,
    generate_ephemeral_workload_key,
    issue_workload_identity,
)
from codetrials.attestation.manifests import (
    RuntimeManifestInput,
    RuntimeReferenceManifest,
    build_runtime_manifest,
)
from codetrials.attestation.manifests.runtime import ModelIdentity, ToolBundleIdentity
from codetrials.attestation.privacy import check_public_tree
from codetrials.attestation.provenance import ArtifactIdentity, verify_provenance
from codetrials.attestation.providers import AttestationEvidence
from codetrials.attestation.reasons import all_reason_codes
from codetrials.attestation.references import ReferenceValueSet, build_reference_values
from codetrials.attestation.secrets import (
    FixtureSecretStore,
    SecretReleaseBroker,
    SecretReleasePolicy,
)
from codetrials.attestation.storage import AttestationWorkspace
from codetrials.exchange.common import hash_obj
from codetrials.exchange.signing import FixtureProvider
from codetrials.git.repo import discover_repository

app = typer.Typer(help="Verifiable runtime attestation and execution receipts.")
provenance_app = typer.Typer(help="Verify build-to-runtime provenance.")
manifest_app = typer.Typer(help="Build and compare Runtime Reference Manifests.")
references_app = typer.Typer(help="Build and appraise explicit reference values.")
identity_app = typer.Typer(help="Issue deployment-scoped attested workload identities.")
secrets_app = typer.Typer(help="Evaluate attestation-gated secret release.")
app.add_typer(provenance_app, name="provenance")
app.add_typer(manifest_app, name="manifest")
app.add_typer(references_app, name="references")
app.add_typer(identity_app, name="identity")
app.add_typer(secrets_app, name="secrets")
console = Console()


def _workspace() -> AttestationWorkspace:
    repo = discover_repository(Path.cwd(), allow_dirty=True)
    return AttestationWorkspace(repo.root)


@app.command("init")
def init_command(
    profile: Annotated[str, typer.Option("--profile")] = "fixture",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Initialize the contained, offline-first attestation workspace."""

    workspace = _workspace()
    result = workspace.init(cast("Any", profile))
    if out is not None:
        destination = workspace.safe_child(out) if not out.is_absolute() else out
        destination.mkdir(parents=True, exist_ok=True)
    console.print_json(data=result)


@app.command("status")
def status_command() -> None:
    console.print_json(data=_workspace().status())


@app.command("doctor")
def doctor_command() -> None:
    checks = _workspace().doctor()
    console.print_json(data=checks)
    if any(check["status"] == "fail" for check in checks):
        raise typer.Exit(1)


@app.command("reasons")
def reasons_command() -> None:
    for code in all_reason_codes():
        console.print(code)


@app.command("privacy-check")
def privacy_command(target: Annotated[Path | None, typer.Argument()] = None) -> None:
    workspace = _workspace()
    result = check_public_tree(target or workspace.root)
    console.print_json(data=result.to_dict())
    if result.status != "passed":
        raise typer.Exit(1)


@app.command("verify")
def verify_command(
    evidence: Annotated[Path, typer.Option("--evidence")],
    references: Annotated[Path, typer.Option("--references")],
    policy: Annotated[Path, typer.Option("--policy")],
    out: Annotated[Path | None, typer.Option("--out")] = None,
    provenance_valid: Annotated[
        bool,
        typer.Option("--provenance-valid/--provenance-invalid"),
    ] = False,
) -> None:
    """Appraise normalized evidence against references and policy."""

    result = appraise_evidence(
        AttestationEvidence.model_validate(_object_file(evidence)),
        ReferenceValueSet.model_validate(_object_file(references)),
        AppraisalPolicy.model_validate(_object_file(policy)),
        provenance_valid=provenance_valid,
    )
    payload = result.model_dump(mode="json")
    if out is not None:
        workspace = _workspace()
        destination = out.resolve(strict=False)
        if not destination.is_relative_to(workspace.repo_root) or destination.is_symlink():
            raise typer.BadParameter("output must be a contained non-symlink repository path")
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(
            json.dumps(payload, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
    console.print_json(data=payload)


@app.command("clean")
def clean_command(
    dry_run: Annotated[bool, typer.Option("--dry-run")] = False,
    confirm: Annotated[bool, typer.Option("--confirm")] = False,
) -> None:
    console.print(json.dumps(_workspace().clean(dry_run=dry_run, confirm=confirm), sort_keys=True))


@provenance_app.command("verify")
def provenance_verify_command(
    artifact: Annotated[Path, typer.Option("--artifact")],
    provenance: Annotated[Path, typer.Option("--provenance")],
    out: Annotated[Path | None, typer.Option("--out")] = None,
    expected_builder: Annotated[str | None, typer.Option("--expected-builder")] = None,
) -> None:
    """Appraise an artifact's SLSA/in-toto/OCI provenance projection."""

    artifact_payload: object = json.loads(artifact.read_text(encoding="utf-8"))
    provenance_payload: object = json.loads(provenance.read_text(encoding="utf-8"))
    if not isinstance(artifact_payload, dict) or not isinstance(provenance_payload, dict):
        raise typer.BadParameter("artifact and provenance must be JSON objects")
    identity = ArtifactIdentity.model_validate(artifact_payload)
    result = verify_provenance(
        identity, cast("dict[str, object]", provenance_payload),
        expected_builder=expected_builder,
    )
    payload = result.model_dump(mode="json")
    if out is not None:
        destination = out.resolve(strict=False)
        repo_root = _workspace().repo_root
        if not destination.is_relative_to(repo_root) or destination.is_symlink():
            raise typer.BadParameter("output must be a contained non-symlink repository path")
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(
            json.dumps(payload, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
    console.print_json(data=payload)


@manifest_app.command("build")
def manifest_build_command(
    artifact: Annotated[Path, typer.Option("--artifact")],
    model: Annotated[Path, typer.Option("--model")],
    tools: Annotated[Path, typer.Option("--tools")],
    config: Annotated[Path, typer.Option("--config")],
    policy: Annotated[Path, typer.Option("--policy")],
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Build a source-free Runtime Reference Manifest from component projections."""

    artifact_data = _object_file(artifact)
    model_data = _object_file(model)
    tools_data = _object_file(tools)
    config_data = _object_file(config)
    policy_data = _object_file(policy)
    identity = ArtifactIdentity.model_validate(artifact_data)
    bindings = config_data.pop("bindings", {})
    if not isinstance(bindings, dict):
        raise typer.BadParameter("config bindings must be an object")
    binding = cast("dict[str, object]", bindings)
    value = RuntimeManifestInput(
        agent_identity_hash=str(binding.get("agent_identity_hash", "sha256:" + "0" * 64)),
        artifact_digest=identity.digest,
        model=ModelIdentity.model_validate(model_data),
        tools=ToolBundleIdentity.model_validate(tools_data),
        configuration=config_data,
        policy=policy_data,
        dependency_manifest_digest=str(
            binding.get("dependency_manifest_digest", "sha256:" + "0" * 64)
        ),
        passport_hash=str(binding.get("passport_hash", "sha256:" + "0" * 64)),
        agent_card_hash=str(binding.get("agent_card_hash", "sha256:" + "0" * 64)),
        authority_hash=str(binding.get("authority_hash", "sha256:" + "0" * 64)),
        expected_platform=str(binding.get("expected_platform", identity.platform_category)),
        expected_tee=str(binding.get("expected_tee", "fixture-tee")),
        debug_allowed=bool(binding.get("debug_allowed", False)),
        minimum_tcb=str(binding.get("minimum_tcb", "fixture-current")),
        valid_from=str(binding.get("valid_from", "2026-01-01T00:00:00Z")),
        valid_until=str(binding.get("valid_until", "2026-01-01T01:00:00Z")),
        limitations=["fixture_signing"] if out is None else [],
    )
    payload = build_runtime_manifest(value).model_dump(mode="json")
    if out is not None:
        workspace = _workspace()
        destination = out.resolve(strict=False)
        if not destination.is_relative_to(workspace.repo_root) or destination.is_symlink():
            raise typer.BadParameter("output must be a contained non-symlink repository path")
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(
            json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
    console.print_json(data=payload)


@references_app.command("build")
def references_build_command(
    manifest: Annotated[Path, typer.Option("--manifest")],
    out: Annotated[Path | None, typer.Option("--out")] = None,
    issuer_hash: Annotated[
        str,
        typer.Option("--issuer-hash"),
    ] = "sha256:" + "0" * 64,
) -> None:
    """Build versioned reference values from a Runtime Reference Manifest."""

    manifest_data = _object_file(manifest)
    payload = build_reference_values(
        RuntimeReferenceManifest.model_validate(manifest_data),
        issuer_hash=issuer_hash,
    ).model_dump(mode="json")
    if out is not None:
        workspace = _workspace()
        destination = out.resolve(strict=False)
        if not destination.is_relative_to(workspace.repo_root) or destination.is_symlink():
            raise typer.BadParameter("output must be a contained non-symlink repository path")
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(
            json.dumps(payload, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
    console.print_json(data=payload)


@identity_app.command("bind")
def identity_bind_command(
    attestation: Annotated[Path, typer.Option("--attestation")],
    manifest: Annotated[Path, typer.Option("--manifest")],
    passport: Annotated[Path, typer.Option("--passport")],
    out: Annotated[Path | None, typer.Option("--out")] = None,
    audience: Annotated[str, typer.Option("--audience")] = "codetrials-runtime",
    deployment: Annotated[str, typer.Option("--deployment")] = "local-fixture",
) -> None:
    """Bind fresh workload-key material to a verified runtime and Passport."""

    result = RuntimeAttestationResult.model_validate(_object_file(attestation))
    runtime_manifest = RuntimeReferenceManifest.model_validate(_object_file(manifest))
    passport_payload = _object_file(passport)
    if hash_obj(passport_payload) != runtime_manifest.passport_hash:
        raise typer.BadParameter("passport hash does not match Runtime Reference Manifest")
    identity = issue_workload_identity(
        result,
        runtime_manifest,
        generate_ephemeral_workload_key(),
        deployment_id_hash=hash_obj({"deployment": deployment}),
        audience=[audience],
        valid_from=runtime_manifest.valid_from,
        valid_until=runtime_manifest.valid_until,
        provider=FixtureProvider(),
        attestation_verifier=FixtureProvider(),
        manifest_verifier=FixtureProvider(),
    )
    payload = identity.model_dump(mode="json")
    if out is not None:
        workspace = _workspace()
        destination = out.resolve(strict=False)
        if not destination.is_relative_to(workspace.repo_root) or destination.is_symlink():
            raise typer.BadParameter("output must be a contained non-symlink repository path")
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(
            json.dumps(payload, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
    console.print_json(data=payload)


@secrets_app.command("release")
def secret_release_command(
    identity: Annotated[Path, typer.Option("--identity")],
    attestation: Annotated[Path, typer.Option("--attestation")],
    secret: Annotated[str, typer.Option("--secret")],
    dry_run: Annotated[bool, typer.Option("--dry-run/--real")] = True,
) -> None:
    """Evaluate a value-free secret release; real release is disabled by default."""

    workload_identity = AttestedWorkloadIdentity.model_validate(_object_file(identity))
    result = RuntimeAttestationResult.model_validate(_object_file(attestation))
    registry = IdentityRegistry()
    registry.register(workload_identity)
    audience = workload_identity.audience[0] if workload_identity.audience else "missing"
    policy = SecretReleasePolicy(
        policy_id="cli-derived-dry-run",
        secret_category="configured_reference",
        required_runtime_policy_hash=result.policy_hash,
        required_manifest_hash=workload_identity.runtime_manifest_hash,
        allowed_audiences=[audience],
        maximum_lease_seconds=300,
    )
    outcome = SecretReleaseBroker(
        FixtureSecretStore({secret: b"fixture-value-never-read-in-dry-run"})
    ).release(
        secret,
        workload_identity,
        result,
        policy,
        registry,
        FixtureProvider(),
        now=workload_identity.valid_from,
        lease_expires_at=workload_identity.valid_from,
        dry_run=dry_run,
    )
    console.print_json(data=outcome.receipt.model_dump(mode="json"))
    if outcome.receipt.decision == "denied":
        raise typer.Exit(1)


def _object_file(path: Path) -> dict[str, object]:
    parsed: object = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(parsed, dict):
        raise typer.BadParameter(f"{path.name} must contain an object")
    return cast("dict[str, object]", parsed)
