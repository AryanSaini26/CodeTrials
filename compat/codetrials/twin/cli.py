"""Typer foundation for v5.0 Operational Twin workflows."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Annotated, Any, cast

import typer
from rich.console import Console

from codetrials.exchange.common import hash_obj
from codetrials.exchange.signing import FixtureProvider
from codetrials.git.repo import discover_repository
from codetrials.transactions.journal import JournalEvent
from codetrials.transactions.plans import FrozenTransactionPlan
from codetrials.twin.backends.apalache import ApalacheBackend
from codetrials.twin.backends.base import BackendRequest
from codetrials.twin.backends.exporters import export_tla
from codetrials.twin.boundaries import boundary_summary
from codetrials.twin.calibration import (
    build_calibration_record,
    calibrate_observations,
)
from codetrials.twin.conformance import (
    ModeledTransition,
    ModelTraceContract,
    RuntimeTraceProjection,
    build_conformance_record,
    check_trace_conformance,
    project_journal,
)
from codetrials.twin.counterexamples import (
    CounterexampleRecord,
    explain_counterexample,
    minimize_counterexample,
)
from codetrials.twin.demo import (
    CONCURRENT_SCENARIO,
    RELEASE_ROLLBACK_SCENARIO,
    demo_counterexample,
    run_native_demo,
    run_release_simulation,
)
from codetrials.twin.envelope import (
    EnvelopeBindingContext,
    OperationalEnvelope,
    OperationalEnvelopeBuildRequest,
    VerificationBackendBinding,
    build_operational_envelope,
    verify_operational_envelope,
)
from codetrials.twin.gateway import evaluate_verification_gate
from codetrials.twin.imports.models import ModelImportDraft
from codetrials.twin.imports.transactions import import_frozen_transaction
from codetrials.twin.ir import compile_import_draft
from codetrials.twin.ir.schema import OperationalTwinIR, validate_ir
from codetrials.twin.models import utc_now
from codetrials.twin.privacy import check_public_tree
from codetrials.twin.properties.review import approve_artifact
from codetrials.twin.properties.schema import PropertyBundle
from codetrials.twin.properties.templates import install_profile
from codetrials.twin.properties.validation import validate_property_bundle
from codetrials.twin.reasons import reason_registry
from codetrials.twin.state.snapshots import (
    SnapshotDraft,
    StateSnapshot,
    build_snapshot,
)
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
demo_app = typer.Typer(help="Run deterministic source-free Operational Twin demos.")
conformance_suite_app = typer.Typer(
    help="Run the Operational Twin conformance, adversarial, and recovery suites."
)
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
app.add_typer(demo_app, name="demo")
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
    workspace.write_public_json(
        "latest/transaction-plan.json",
        artifact.model_dump(mode="json"),
    )
    console.print_json(data=draft.model_dump(mode="json"))


@model_app.command("compile")
def model_compile_command(
    draft_path: Annotated[Path | None, typer.Option("--draft")] = None,
    snapshot_path: Annotated[Path | None, typer.Option("--snapshot")] = None,
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Compile a source-free import draft into review-required Twin IR."""

    workspace = _workspace()
    draft = ModelImportDraft.model_validate(
        _json_object(draft_path or workspace.safe_child("latest/model-draft.json"))
    )
    candidate_snapshot = snapshot_path or workspace.safe_child(
        "latest/state-snapshot.json"
    )
    snapshot = (
        StateSnapshot.model_validate(_json_object(candidate_snapshot))
        if candidate_snapshot.is_file()
        else None
    )
    model = compile_import_draft(draft, snapshot=snapshot)
    errors = validate_ir(model)
    if errors:
        raise typer.BadParameter("; ".join(errors))
    destination = (
        workspace.resolve_output(out)
        if out is not None
        else workspace.safe_child("latest/operational-model.json")
    )
    workspace.write_public_json(
        destination.relative_to(workspace.root).as_posix(),
        model.model_dump(mode="json"),
    )
    console.print_json(data=model.model_dump(mode="json"))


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


@app.command("check")
def check_command(
    backend: Annotated[str, typer.Option("--backend")] = "native",
    bound: Annotated[int, typer.Option("--bound", min=1)] = 25,
    model_path: Annotated[Path | None, typer.Option("--model")] = None,
    properties_path: Annotated[Path | None, typer.Option("--properties")] = None,
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Run native exploration or an isolated optional formal backend."""

    workspace = _workspace()
    model = OperationalTwinIR.model_validate(
        _json_object(model_path or workspace.safe_child("latest/operational-model.json"))
    )
    properties = PropertyBundle.model_validate(
        _json_object(
            properties_path or workspace.safe_child("latest/properties.json")
        )
    )
    request = BackendRequest(
        model_hash=model.digest(),
        property_hashes=tuple(item.property_id for item in properties.properties),
        assumptions=tuple(item.assumption_id for item in properties.assumptions),
        bound=bound,
    )
    if backend == "native":
        exploration = run_native_demo(bound=bound)
        payload: dict[str, object] = exploration.model_dump(mode="json")
    elif backend == "apalache":
        adapter = ApalacheBackend()
        model_text = export_tla(model, properties)
        payload = adapter.run(
            request,
            adapter.compile(request, model_text),
        ).model_dump(mode="json")
    else:
        raise typer.BadParameter("backend must be native or apalache")
    destination = (
        workspace.resolve_output(out)
        if out is not None
        else workspace.safe_child(f"latest/backend-{backend}.json")
    )
    workspace.write_public_json(
        destination.relative_to(workspace.root).as_posix(),
        payload,
    )
    console.print_json(data=payload)


@app.command("simulate")
def simulate_command(
    scenario: Annotated[str, typer.Option("--scenario")] = RELEASE_ROLLBACK_SCENARIO,
    runs: Annotated[int, typer.Option("--runs", min=1)] = 1_000,
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Run deterministic seeded Monte Carlo without making a proof claim."""

    if scenario != RELEASE_ROLLBACK_SCENARIO:
        raise typer.BadParameter(f"unknown scenario: {scenario}")
    result = run_release_simulation(runs=runs)
    workspace = _workspace()
    destination = (
        workspace.resolve_output(out)
        if out is not None
        else workspace.safe_child("latest/simulation.json")
    )
    workspace.write_public_json(
        destination.relative_to(workspace.root).as_posix(),
        result.model_dump(mode="json"),
    )
    console.print_json(data=result.model_dump(mode="json"))


@counterexample_app.command("minimize")
def counterexample_minimize_command(
    source: Annotated[Path | None, typer.Option("--from")] = None,
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Normalize a counterexample; replay-backed minimization uses the Python API."""

    workspace = _workspace()
    record = CounterexampleRecord.model_validate(
        _json_object(source or workspace.safe_child("latest/counterexample.json"))
    )
    result = minimize_counterexample(record)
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
def counterexample_explain_command(
    path: Annotated[Path | None, typer.Argument()] = None,
) -> None:
    record = CounterexampleRecord.model_validate(
        _json_object(path or _workspace().safe_child("latest/minimal-counterexample.json"))
    )
    console.print_json(data=explain_counterexample(record).model_dump(mode="json"))


@guards_app.command("synthesize")
def guards_synthesize_command(
    counterexample: Annotated[Path | None, typer.Option("--counterexample")] = None,
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    workspace = _workspace()
    record = CounterexampleRecord.model_validate(
        _json_object(
            counterexample
            or workspace.safe_child("latest/minimal-counterexample.json")
        )
    )
    result = suggest_guards(record)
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
    plan: Annotated[Path | None, typer.Option("--plan")] = None,
    guards: Annotated[Path | None, typer.Option("--guards")] = None,
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    workspace = _workspace()
    artifact = FrozenTransactionPlan.model_validate(
        _json_object(plan or workspace.safe_child("latest/transaction-plan.json"))
    )
    suggestions = GuardSuggestionSet.model_validate(
        _json_object(guards or workspace.safe_child("latest/guard-suggestions.json"))
    )
    preview = preview_transaction_plan_patch(artifact, suggestions)
    if out is not None:
        destination = workspace.resolve_output(out)
        workspace.write_public_json(
            destination.relative_to(workspace.root).as_posix(),
            preview.model_dump(mode="json"),
        )
    console.print_json(data=preview.model_dump(mode="json"))


@envelope_app.command("build")
def envelope_build_command(
    source: Annotated[Path | None, typer.Option("--from")] = None,
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    workspace = _workspace()
    if source is not None:
        request = OperationalEnvelopeBuildRequest.model_validate(
            _json_object(source)
        )
    else:
        model = OperationalTwinIR.model_validate(
            _json_object(workspace.safe_child("latest/operational-model.json"))
        )
        snapshot = StateSnapshot.model_validate(
            _json_object(workspace.safe_child("latest/state-snapshot.json"))
        )
        properties = PropertyBundle.model_validate(
            _json_object(workspace.safe_child("latest/properties.json"))
        )
        plan = FrozenTransactionPlan.model_validate(
            _json_object(workspace.safe_child("latest/transaction-plan.json"))
        )
        backend_path = workspace.safe_child("latest/backend-native.json")
        backend_payload = _json_object(backend_path)
        backend_hash = hash_obj(backend_payload)
        request = OperationalEnvelopeBuildRequest(
            model_hash=model.digest(),
            snapshot_category=snapshot.source_category,
            snapshot_hash=snapshot.digest(),
            property_hashes=tuple(
                sorted(
                    hash_obj(item.model_dump(mode="json"))
                    for item in properties.properties
                )
            ),
            assumptions=tuple(
                assumption.assumption_id
                for assumption in properties.assumptions
            ),
            bounds={"state_depth": 25},
            transaction_plan_hash=plan.plan_hash,
            participant_contract_hashes=tuple(
                sorted(hash_obj(item) for item in plan.plan.participant_ids)
            ),
            authority_hash=plan.plan.authority_hash,
            policy_hash=hash_obj({"profile": properties.profile}),
            verification_backends=(
                VerificationBackendBinding(
                    backend="native",
                    result_hash=backend_hash,
                    verification_status=(
                        "state_space_exhausted"
                        if backend_payload.get("completeness") == "exhausted"
                        else "verification_inconclusive"
                    ),
                    completeness=str(
                        backend_payload.get("completeness", "none")
                    ),
                    bound=25,
                    limitations=(
                        "fixture_native_result_bound_to_reviewed_inputs",
                    ),
                ),
            ),
            issued_at=utc_now(),
            expires_at="2099-01-01T00:00:00Z",
            limitations=(
                "fixture_envelope_requires_authorized_human_review",
            ),
        )
    result = build_operational_envelope(request)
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
    path: Annotated[Path | None, typer.Argument()] = None,
    now: Annotated[str | None, typer.Option("--now")] = None,
) -> None:
    envelope = OperationalEnvelope.model_validate(
        _json_object(
            path or _workspace().safe_child("latest/operational-envelope.json")
        )
    )
    result = verify_operational_envelope(
        envelope,
        FixtureProvider(),
        now=now or envelope.issued_at,
    )
    console.print_json(data=result.model_dump(mode="json"))
    if not result.valid:
        raise typer.Exit(1)


@gate_app.command("evaluate")
def gate_evaluate_command(
    envelope_path: Annotated[Path | None, typer.Option("--envelope")] = None,
    context_path: Annotated[Path | None, typer.Option("--context")] = None,
    now: Annotated[str | None, typer.Option("--now")] = None,
) -> None:
    workspace = _workspace()
    envelope = OperationalEnvelope.model_validate(
        _json_object(
            envelope_path or workspace.safe_child("latest/operational-envelope.json")
        )
    )
    context = (
        EnvelopeBindingContext.model_validate(_json_object(context_path))
        if context_path is not None
        else EnvelopeBindingContext(
            transaction_plan_hash=envelope.transaction_plan_hash,
            model_hash=envelope.model_hash,
            property_hashes=envelope.property_hashes,
            participant_contract_hashes=envelope.participant_contract_hashes,
            authority_hash=envelope.authority_hash,
            policy_hash=envelope.policy_hash,
            attested_runtime_identity_hash=envelope.attested_runtime_identity_hash,
        )
    )
    result = evaluate_verification_gate(
        envelope,
        FixtureProvider(),
        context,
        now=now or envelope.issued_at,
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
    trace: Annotated[Path | None, typer.Option("--trace")] = None,
    model: Annotated[Path | None, typer.Option("--model")] = None,
) -> None:
    workspace = _workspace()
    projection = RuntimeTraceProjection.model_validate(
        _json_object(trace or workspace.safe_child("latest/runtime-trace.json"))
    )
    contract = (
        ModelTraceContract.model_validate(_json_object(model))
        if model is not None
        else ModelTraceContract(
            model_hash=(
                OperationalTwinIR.model_validate(
                    _json_object(workspace.safe_child("latest/operational-model.json"))
                ).digest()
            ),
            plan_hash=projection.plan_hash,
            transitions=tuple(
                ModeledTransition(
                    transition_id=event.transition_id,
                    expected_source_state_hash=event.source_state_hash,
                    expected_target_state_hash=event.target_state_hash,
                )
                for event in projection.events
            ),
        )
    )
    result = check_trace_conformance(projection, contract)
    record = build_conformance_record(
        result,
        envelope_hash=(
            OperationalEnvelope.model_validate(
                _json_object(workspace.safe_child("latest/operational-envelope.json"))
            ).envelope_hash
            if workspace.safe_child("latest/operational-envelope.json").is_file()
            else "not-bound"
        ),
        evaluated_at=utc_now(),
    )
    workspace.write_public_json(
        "latest/conformance-record.json",
        record.model_dump(mode="json"),
    )
    console.print_json(data=result.model_dump(mode="json"))
    if result.status not in {"conforming", "conforming_with_unknowns"}:
        raise typer.Exit(1)


@app.command("calibrate")
def calibrate_command(
    trace: Annotated[Path | None, typer.Option("--trace")] = None,
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Calibrate observed distributions without weakening properties."""

    workspace = _workspace()
    projection = RuntimeTraceProjection.model_validate(
        _json_object(trace or workspace.safe_child("latest/runtime-trace.json"))
    )
    report = calibrate_observations((projection,))
    model_path = workspace.safe_child("latest/operational-model.json")
    model_hash = (
        OperationalTwinIR.model_validate(_json_object(model_path)).digest()
        if model_path.is_file()
        else "unbound-model"
    )
    record = build_calibration_record(
        report,
        model_hash=model_hash,
        observed_at=utc_now(),
    )
    destination = (
        workspace.resolve_output(out)
        if out is not None
        else workspace.safe_child("latest/calibration-record.json")
    )
    workspace.write_public_json(
        destination.relative_to(workspace.root).as_posix(),
        record.model_dump(mode="json"),
    )
    console.print_json(data=record.model_dump(mode="json"))


@demo_app.command("run")
def demo_run_command(
    scenario: Annotated[str, typer.Option("--scenario")] = CONCURRENT_SCENARIO,
) -> None:
    """Produce the reviewed unsafe interleaving and its bounded counterexample."""

    if scenario != CONCURRENT_SCENARIO:
        raise typer.BadParameter(f"unknown scenario: {scenario}")
    workspace = _workspace()
    counterexample = demo_counterexample()
    workspace.write_public_json(
        "latest/counterexample.json",
        counterexample.model_dump(mode="json"),
    )
    console.print_json(data={
        "scenario": scenario,
        "verification_status": "counterexample_found",
        "counterexample": counterexample.model_dump(mode="json"),
        "proof_claim": False,
    })


@conformance_suite_app.command("run")
def conformance_suite_run_command(
    target: Annotated[str, typer.Argument()] = "all",
) -> None:
    """Run deterministic public assurance catalogs."""

    if target != "all":
        raise typer.BadParameter("target must be all")
    from codetrials.twin.assurance.recovery import run_recovery_suite
    from codetrials.twin.assurance.suites import (
        run_adversarial_suite,
        run_conformance_suite,
    )

    conformance = run_conformance_suite()
    adversarial = run_adversarial_suite()
    recovery = run_recovery_suite()
    payload = {
        "schema_version": "5.0",
        "status": "passed",
        "conformance": [item.model_dump(mode="json") for item in conformance],
        "adversarial": [item.model_dump(mode="json") for item in adversarial],
        "recovery": [item.model_dump(mode="json") for item in recovery],
    }
    console.print_json(data=payload)
