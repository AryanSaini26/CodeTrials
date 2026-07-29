"""Typer foundation for v5.0 Operational Twin workflows."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Annotated, Any, cast

import typer
from rich.console import Console

from codetrials.exchange.signing import FixtureProvider
from codetrials.git.repo import discover_repository
from codetrials.transactions.journal import JournalEvent
from codetrials.transactions.plans import FrozenTransactionPlan
from codetrials.twin.boundaries import boundary_summary
from codetrials.twin.conformance import (
    ModelTraceContract,
    RuntimeTraceProjection,
    check_trace_conformance,
    project_journal,
)
from codetrials.twin.counterexamples import (
    CounterexampleRecord,
    explain_counterexample,
    minimize_counterexample,
)
from codetrials.twin.envelope import (
    EnvelopeBindingContext,
    OperationalEnvelope,
    OperationalEnvelopeBuildRequest,
    build_operational_envelope,
    verify_operational_envelope,
)
from codetrials.twin.gateway import evaluate_verification_gate
from codetrials.twin.imports.transactions import import_frozen_transaction
from codetrials.twin.ir.schema import OperationalTwinIR
from codetrials.twin.models import utc_now
from codetrials.twin.privacy import check_public_tree
from codetrials.twin.properties.review import approve_artifact
from codetrials.twin.properties.schema import PropertyBundle
from codetrials.twin.properties.templates import install_profile
from codetrials.twin.properties.validation import validate_property_bundle
from codetrials.twin.reasons import reason_registry
from codetrials.twin.state.snapshots import SnapshotDraft, build_snapshot
from codetrials.twin.storage import TwinWorkspace
from codetrials.twin.synthesis import (
    GuardSuggestionSet,
    preview_transaction_plan_patch,
    suggest_guards,
)

app = typer.Typer(help="Build and verify bounded Operational Twin models.")
model_app = typer.Typer(help="Import, compile, and review Operational Twin models.")
property_app = typer.Typer(help="Install, validate, and review property specifications.")
state_app = typer.Typer(help="Capture and inspect source-free operational state.")
counterexample_app = typer.Typer(help="Minimize and explain model counterexamples.")
guards_app = typer.Typer(help="Synthesize review-required runtime guards.")
plan_app = typer.Typer(help="Preview guarded Transaction Plan revisions.")
envelope_app = typer.Typer(help="Build and independently verify Operational Envelopes.")
gate_app = typer.Typer(help="Evaluate Operational Envelope execution gates.")
trace_app = typer.Typer(help="Project source-free runtime evidence into Twin traces.")
conformance_app = typer.Typer(help="Compare projected runtime traces to approved models.")
app.add_typer(model_app, name="model")
app.add_typer(property_app, name="property")
app.add_typer(state_app, name="state")
app.add_typer(counterexample_app, name="counterexample")
app.add_typer(guards_app, name="guards")
app.add_typer(plan_app, name="plan")
app.add_typer(envelope_app, name="envelope")
app.add_typer(gate_app, name="gate")
app.add_typer(trace_app, name="trace")
app.add_typer(conformance_app, name="conformance")
console = Console()


def _workspace() -> TwinWorkspace:
    repository = discover_repository(Path.cwd(), allow_dirty=True)
    return TwinWorkspace(repository.root)


def _json_object(path: Path) -> dict[str, object]:
    payload: object = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise typer.BadParameter(f"{path} must contain a JSON object")
    return cast("dict[str, object]", payload)


@app.command("init")
def init_command(
    profile: Annotated[str, typer.Option("--profile")] = "fixture",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Initialize the contained, source-free Twin workspace."""

    workspace = _workspace()
    result = workspace.init(cast("Any", profile))
    if out is not None:
        workspace.resolve_output(out).mkdir(parents=True, exist_ok=True)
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
    console.print_json(data=list(reason_registry()))


@app.command("privacy-check")
def privacy_command(target: Annotated[Path | None, typer.Argument()] = None) -> None:
    workspace = _workspace()
    result = check_public_tree(target or workspace.root)
    console.print_json(data=result.to_dict())
    if result.status != "passed":
        raise typer.Exit(1)


@app.command("boundaries")
def boundaries_command() -> None:
    console.print_json(data=boundary_summary())


@app.command("clean")
def clean_command(
    dry_run: Annotated[bool, typer.Option("--dry-run")] = False,
    confirm: Annotated[bool, typer.Option("--confirm")] = False,
) -> None:
    console.print_json(data=_workspace().clean(dry_run=dry_run, confirm=confirm))


@state_app.command("snapshot")
def state_snapshot_command(
    source: Annotated[Path, typer.Option("--from")],
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    draft = SnapshotDraft.model_validate(_json_object(source))
    snapshot = build_snapshot(
        model_id=draft.model_id,
        source_category=draft.source_category,
        captured_at=draft.captured_at,
        expires_at=draft.expires_at,
        variables=draft.variables,
        environment=draft.environment,
        resources=draft.resources,
        causal=draft.causal,
        limitations=draft.limitations,
    )
    workspace = _workspace()
    destination = (
        workspace.resolve_output(out)
        if out is not None
        else workspace.safe_child("latest/state-snapshot.json")
    )
    relative = destination.relative_to(workspace.root).as_posix()
    workspace.write_public_json(relative, snapshot.model_dump(mode="json"))
    console.print_json(data=snapshot.model_dump(mode="json"))


@model_app.command("import-transaction")
def model_import_transaction_command(
    plan: Annotated[Path, typer.Option("--plan")],
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    artifact = FrozenTransactionPlan.model_validate(_json_object(plan))
    draft = import_frozen_transaction(artifact)
    workspace = _workspace()
    destination = (
        workspace.resolve_output(out)
        if out is not None
        else workspace.safe_child("latest/model-draft.json")
    )
    relative = destination.relative_to(workspace.root).as_posix()
    workspace.write_public_json(relative, draft.model_dump(mode="json"))
    console.print_json(data=draft.model_dump(mode="json"))


@property_app.command("install")
def property_install_command(
    profile: Annotated[str, typer.Option("--profile")],
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    bundle = install_profile(profile)
    workspace = _workspace()
    destination = (
        workspace.resolve_output(out)
        if out is not None
        else workspace.safe_child("latest/properties.json")
    )
    relative = destination.relative_to(workspace.root).as_posix()
    workspace.write_public_json(relative, bundle.model_dump(mode="json"))
    console.print_json(data=bundle.model_dump(mode="json"))


@model_app.command("review")
def model_review_command(
    path: Annotated[Path | None, typer.Argument()] = None,
    confirm: Annotated[bool, typer.Option("--confirm")] = False,
) -> None:
    if not confirm:
        raise typer.BadParameter("model review requires --confirm")
    workspace = _workspace()
    target = path or workspace.safe_child("latest/operational-model.json")
    model = OperationalTwinIR.model_validate(_json_object(target))
    record = approve_artifact(
        artifact_type="operational_twin_model",
        artifact_hash=model.digest(),
        artifact_version=model.model_version,
        reviewer_category="authorized_model_reviewer",
        approved_at=utc_now(),
        limitations=model.limitations,
    )
    workspace.write_public_json(
        "latest/model-review.json", record.model_dump(mode="json")
    )
    console.print_json(data=record.model_dump(mode="json"))


@property_app.command("review")
def property_review_command(
    path: Annotated[Path | None, typer.Argument()] = None,
    confirm: Annotated[bool, typer.Option("--confirm")] = False,
) -> None:
    if not confirm:
        raise typer.BadParameter("property review requires --confirm")
    workspace = _workspace()
    target = path or workspace.safe_child("latest/properties.json")
    bundle = PropertyBundle.model_validate(_json_object(target))
    errors = validate_property_bundle(bundle)
    if errors:
        raise typer.BadParameter("; ".join(errors))
    limitations = tuple(
        sorted({
            limitation
            for item in bundle.properties
            for limitation in item.limitations
        })
    )
    record = approve_artifact(
        artifact_type="property_bundle",
        artifact_hash=bundle.digest(),
        artifact_version=bundle.bundle_version,
        reviewer_category="authorized_property_reviewer",
        approved_at=utc_now(),
        limitations=limitations,
    )
    workspace.write_public_json(
        "latest/property-review.json", record.model_dump(mode="json")
    )
    console.print_json(data=record.model_dump(mode="json"))


@counterexample_app.command("minimize")
def counterexample_minimize_command(
    source: Annotated[Path, typer.Option("--from")],
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Normalize a counterexample; replay-backed minimization uses the Python API."""

    record = CounterexampleRecord.model_validate(_json_object(source))
    result = minimize_counterexample(record)
    workspace = _workspace()
    destination = (
        workspace.resolve_output(out)
        if out is not None
        else workspace.safe_child("latest/minimal-counterexample.json")
    )
    workspace.write_public_json(
        destination.relative_to(workspace.root).as_posix(),
        result.model_dump(mode="json"),
    )
    console.print_json(data=result.model_dump(mode="json"))


@counterexample_app.command("explain")
def counterexample_explain_command(path: Annotated[Path, typer.Argument()]) -> None:
    record = CounterexampleRecord.model_validate(_json_object(path))
    console.print_json(data=explain_counterexample(record).model_dump(mode="json"))


@guards_app.command("synthesize")
def guards_synthesize_command(
    counterexample: Annotated[Path, typer.Option("--counterexample")],
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    record = CounterexampleRecord.model_validate(_json_object(counterexample))
    result = suggest_guards(record)
    workspace = _workspace()
    destination = (
        workspace.resolve_output(out)
        if out is not None
        else workspace.safe_child("latest/guard-suggestions.json")
    )
    workspace.write_public_json(
        destination.relative_to(workspace.root).as_posix(),
        result.model_dump(mode="json"),
    )
    console.print_json(data=result.model_dump(mode="json"))


@plan_app.command("patch-preview")
def plan_patch_preview_command(
    plan: Annotated[Path, typer.Option("--plan")],
    guards: Annotated[Path, typer.Option("--guards")],
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    artifact = FrozenTransactionPlan.model_validate(_json_object(plan))
    suggestions = GuardSuggestionSet.model_validate(_json_object(guards))
    preview = preview_transaction_plan_patch(artifact, suggestions)
    if out is not None:
        workspace = _workspace()
        destination = workspace.resolve_output(out)
        workspace.write_public_json(
            destination.relative_to(workspace.root).as_posix(),
            preview.model_dump(mode="json"),
        )
    console.print_json(data=preview.model_dump(mode="json"))


@envelope_app.command("build")
def envelope_build_command(
    source: Annotated[Path, typer.Option("--from")],
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    request = OperationalEnvelopeBuildRequest.model_validate(_json_object(source))
    result = build_operational_envelope(request)
    workspace = _workspace()
    destination = (
        workspace.resolve_output(out)
        if out is not None
        else workspace.safe_child("latest/operational-envelope.json")
    )
    workspace.write_public_json(
        destination.relative_to(workspace.root).as_posix(),
        result.model_dump(mode="json"),
    )
    console.print_json(data=result.model_dump(mode="json"))


@envelope_app.command("verify")
def envelope_verify_command(
    path: Annotated[Path, typer.Argument()],
    now: Annotated[str, typer.Option("--now")],
) -> None:
    envelope = OperationalEnvelope.model_validate(_json_object(path))
    result = verify_operational_envelope(envelope, FixtureProvider(), now=now)
    console.print_json(data=result.model_dump(mode="json"))
    if not result.valid:
        raise typer.Exit(1)


@gate_app.command("evaluate")
def gate_evaluate_command(
    envelope_path: Annotated[Path, typer.Option("--envelope")],
    context_path: Annotated[Path, typer.Option("--context")],
    now: Annotated[str, typer.Option("--now")],
) -> None:
    envelope = OperationalEnvelope.model_validate(_json_object(envelope_path))
    context = EnvelopeBindingContext.model_validate(_json_object(context_path))
    result = evaluate_verification_gate(
        envelope,
        FixtureProvider(),
        context,
        now=now,
    )
    console.print_json(data=result.model_dump(mode="json"))
    if result.decision not in {
        "verified_for_execution",
        "verified_with_runtime_guards",
    }:
        raise typer.Exit(1)


@trace_app.command("ingest")
def trace_ingest_command(
    source: Annotated[Path, typer.Option("--from")],
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    payload = _json_object(source)
    raw_events = payload.get("journal_events")
    if not isinstance(raw_events, list):
        raise typer.BadParameter("trace input requires a journal_events list")
    events = [
        JournalEvent.model_validate(item)
        for item in cast("list[object]", raw_events)
    ]
    result = project_journal(events)
    workspace = _workspace()
    destination = (
        workspace.resolve_output(out)
        if out is not None
        else workspace.safe_child("latest/runtime-trace.json")
    )
    workspace.write_public_json(
        destination.relative_to(workspace.root).as_posix(),
        result.model_dump(mode="json"),
    )
    console.print_json(data=result.model_dump(mode="json"))


@conformance_app.command("check")
def conformance_check_command(
    trace: Annotated[Path, typer.Option("--trace")],
    model: Annotated[Path, typer.Option("--model")],
) -> None:
    projection = RuntimeTraceProjection.model_validate(_json_object(trace))
    contract = ModelTraceContract.model_validate(_json_object(model))
    result = check_trace_conformance(projection, contract)
    console.print_json(data=result.model_dump(mode="json"))
    if result.status not in {"conforming", "conforming_with_unknowns"}:
        raise typer.Exit(1)
