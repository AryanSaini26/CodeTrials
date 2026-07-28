"""Typer foundation for verifiable agent transactions."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated, Any, cast

import typer
from rich.console import Console

from codetrials.exchange.signing import FixtureProvider
from codetrials.git.repo import discover_repository
from codetrials.transactions.intents import TransactionIntent, normalize_intent, validate_intent
from codetrials.transactions.journal import DurableTransactionJournal, verify_journal
from codetrials.transactions.participants import ParticipantCapabilityManifest
from codetrials.transactions.participants.capabilities import capability_projection
from codetrials.transactions.plans import (
    FrozenTransactionPlan,
    PlanStep,
    TransactionPlan,
    compare_plans,
    compile_plan,
    freeze_plan,
    validate_plan,
    verify_frozen_plan,
)
from codetrials.transactions.privacy import check_public_tree
from codetrials.transactions.reasons import reason_registry
from codetrials.transactions.reconciliation import (
    FixtureReconciliationProbe,
    build_reconciliation_record,
    build_repair_plan,
    reconcile_outcome,
)
from codetrials.transactions.resources.identifiers import ResourceIdentifier
from codetrials.transactions.resources.preconditions import capture_precondition
from codetrials.transactions.resources.reservations import ReservationRegistry
from codetrials.transactions.resources.versions import capture_version
from codetrials.transactions.storage import TransactionWorkspace

app = typer.Typer(help="Verifiable agent transactions and durable recovery.")
intent_app = typer.Typer(help="Create and validate Transaction Intent v1 artifacts.")
plan_app = typer.Typer(help="Compile, validate, freeze, and compare Transaction Plan v1 artifacts.")
participants_app = typer.Typer(help="Inspect transaction participant capability manifests.")
preconditions_app = typer.Typer(help="Capture source-free resource preconditions.")
journal_app = typer.Typer(help="Verify append-only transaction journals.")
reconcile_app = typer.Typer(help="Reconcile uncertain participant effects before retry.")
app.add_typer(intent_app, name="intent")
app.add_typer(plan_app, name="plan")
app.add_typer(participants_app, name="participants")
app.add_typer(preconditions_app, name="preconditions")
app.add_typer(journal_app, name="journal")
app.add_typer(reconcile_app, name="reconcile")
console = Console()


def _workspace() -> TransactionWorkspace:
    repo = discover_repository(Path.cwd(), allow_dirty=True)
    return TransactionWorkspace(repo.root)


@app.command("init")
def init_command(
    profile: Annotated[str, typer.Option("--profile")] = "fixture",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Initialize a contained, source-free, external-mutation-disabled workspace."""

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


@app.command("clean")
def clean_command(
    dry_run: Annotated[bool, typer.Option("--dry-run")] = False,
    confirm: Annotated[bool, typer.Option("--confirm")] = False,
) -> None:
    console.print_json(data=_workspace().clean(dry_run=dry_run, confirm=confirm))


def _json_object(path: Path) -> dict[str, object]:
    import json

    payload: object = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise typer.BadParameter(f"{path} must contain a JSON object")
    return cast("dict[str, object]", payload)


def _write_output(relative: str, output: Path | None, payload: object) -> Path:
    workspace = _workspace()
    destination = workspace.resolve_output(output) if output else workspace.safe_child(relative)
    relative_path = destination.relative_to(workspace.root).as_posix()
    return workspace.write_public_json(relative_path, payload)


@intent_app.command("create")
def intent_create_command(
    source: Annotated[Path, typer.Option("--from")],
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    intent = normalize_intent(_json_object(source))
    validation = validate_intent(intent)
    if not validation.valid:
        console.print_json(data=validation.to_dict())
        raise typer.Exit(1)
    payload = intent.model_dump(mode="json")
    _write_output("latest/intent.json", out, payload)
    console.print_json(data=payload)


@plan_app.command("compile")
def plan_compile_command(
    intent_path: Annotated[Path, typer.Option("--intent")],
    steps_path: Annotated[Path, typer.Option("--steps")],
    expected_final_state: Annotated[str, typer.Option("--expected-final-state")],
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    intent = TransactionIntent.model_validate(_json_object(intent_path))
    step_payload = _json_object(steps_path)
    raw_steps = step_payload.get("steps", [])
    if not isinstance(raw_steps, list):
        raise typer.BadParameter("steps file must contain a steps array")
    steps = [
        PlanStep.model_validate(item)
        for item in cast("list[object]", raw_steps)
        if isinstance(item, dict)
    ]
    plan = compile_plan(
        intent,
        steps,
        expected_final_state=expected_final_state,
        final_step_ids=[
            str(item) for item in cast("list[object]", step_payload.get("final_step_ids", []))
        ] or None,
    )
    validation = validate_plan(plan)
    if not validation.valid:
        console.print_json(data=validation.to_dict())
        raise typer.Exit(1)
    payload = plan.model_dump(mode="json")
    _write_output("latest/plan.json", out, payload)
    console.print_json(data=payload)


@plan_app.command("validate")
def plan_validate_command(path: Annotated[Path, typer.Argument()]) -> None:
    result = validate_plan(TransactionPlan.model_validate(_json_object(path)))
    console.print_json(data=result.to_dict())
    if not result.valid:
        raise typer.Exit(1)


@plan_app.command("freeze")
def plan_freeze_command(
    path: Annotated[Path, typer.Argument()],
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    artifact = freeze_plan(TransactionPlan.model_validate(_json_object(path)))
    payload = artifact.model_dump(mode="json")
    _write_output("latest/frozen-plan.json", out, payload)
    console.print_json(data=payload)


@plan_app.command("verify")
def plan_verify_command(path: Annotated[Path, typer.Argument()]) -> None:
    artifact = FrozenTransactionPlan.model_validate(_json_object(path))
    valid = verify_frozen_plan(artifact, FixtureProvider())
    console.print_json(data={"schema_version": "4.9", "valid": valid})
    if not valid:
        raise typer.Exit(1)


@plan_app.command("compare")
def plan_compare_command(
    old: Annotated[Path, typer.Option("--old")],
    new: Annotated[Path, typer.Option("--new")],
) -> None:
    comparison = compare_plans(
        TransactionPlan.model_validate(_json_object(old)),
        TransactionPlan.model_validate(_json_object(new)),
    )
    console.print_json(data=comparison.to_dict())


@participants_app.command("inspect")
def participants_inspect_command(
    source: Annotated[Path, typer.Option("--from")],
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    payload = _json_object(source)
    raw = payload.get("participants", [])
    if not isinstance(raw, list):
        raise typer.BadParameter("participant file must contain a participants array")
    manifests = [
        ParticipantCapabilityManifest.model_validate(item)
        for item in cast("list[object]", raw)
        if isinstance(item, dict)
    ]
    result = {
        "schema_version": "4.9",
        "participants": [capability_projection(item) for item in manifests],
        "all_conformant": all(
            item.conformance_status in {"fixture_passed", "observed_passed"}
            for item in manifests
        ),
    }
    _write_output("latest/participants.json", out, result)
    console.print_json(data=result)


@preconditions_app.command("capture")
def preconditions_capture_command(
    plan_path: Annotated[Path, typer.Option("--plan")],
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    plan = TransactionPlan.model_validate(_json_object(plan_path))
    preconditions: list[dict[str, object]] = []
    for step in plan.steps:
        resource = ResourceIdentifier(
            resource_id=f"resource_{step.resource_hash[-12:]}",
            resource_category=step.resource_category,
            resource_hash=step.resource_hash,
        )
        version = capture_version(
            resource,
            "state_category",
            {"expected": step.expected_state_category, "fixture": True},
        )
        preconditions.append(capture_precondition(version).model_dump(mode="json"))
    payload = {
        "schema_version": "4.9",
        "plan_id": plan.plan_id,
        "preconditions": preconditions,
        "evidence_origin": "fixture",
    }
    _write_output("latest/preconditions.json", out, payload)
    console.print_json(data=payload)


@app.command("reserve")
def reserve_command(
    plan_path: Annotated[Path, typer.Option("--plan")],
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    plan = TransactionPlan.model_validate(_json_object(plan_path))
    registry = ReservationRegistry()
    reservations: list[dict[str, object]] = []
    for step in plan.steps:
        if not step.reservation_required:
            continue
        item = registry.request(
            transaction_id=f"pending_{plan.plan_id}",
            step_id=step.step_id,
            participant_id=step.participant_id,
            resource_hash=step.resource_hash,
            now="2026-08-01T12:00:00Z",
            expires_at="2026-08-01T12:10:00Z",
        )
        reservations.append(
            registry.transition(
                item.reservation_id, "active", now="2026-08-01T12:00:01Z"
            ).model_dump(mode="json")
        )
    payload = {
        "schema_version": "4.9",
        "plan_id": plan.plan_id,
        "reservations": reservations,
        "evidence_origin": "fixture",
    }
    _write_output("latest/reservations.json", out, payload)
    console.print_json(data=payload)


@journal_app.command("verify")
def journal_verify_command(
    transaction: Annotated[str, typer.Option("--transaction")],
    path: Annotated[Path | None, typer.Option("--path")] = None,
) -> None:
    workspace = _workspace()
    journal_path = path or workspace.safe_child(f"journal/{transaction}.jsonl")
    result = verify_journal(
        DurableTransactionJournal(journal_path, transaction).read()
    )
    console.print_json(data=result.to_dict())
    if not result.valid:
        raise typer.Exit(1)


@reconcile_app.command("fixture")
def reconcile_fixture_command(
    transaction: Annotated[str, typer.Option("--transaction")],
    step: Annotated[str, typer.Option("--step")],
    participant: Annotated[str, typer.Option("--participant")],
    fingerprint: Annotated[str, typer.Option("--fingerprint")],
    observed_state: Annotated[str, typer.Option("--observed-state")] = "unknown",
    effect_hash: Annotated[str, typer.Option("--effect-hash")] = "",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Run a deterministic fixture probe; production adapters remain opt-in."""
    evidence = FixtureReconciliationProbe(
        state=observed_state,
        effect_hash=effect_hash,
    ).inspect(
        transaction_id=transaction,
        step_id=step,
        participant_id=participant,
        fingerprint=fingerprint,
    )
    decision = reconcile_outcome(evidence)
    repair = build_repair_plan(decision)
    record = build_reconciliation_record(
        plan_hash="fixture:unbound",
        decision=decision,
        repair_plan=repair,
        recorded_at="2026-08-01T00:00:00Z",
    )
    payload = record.model_dump(mode="json")
    _write_output(f"reconciliation/{transaction}-{step}.json", out, payload)
    console.print_json(data=payload)
