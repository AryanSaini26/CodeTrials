"""Typer foundation for v5.0 Operational Twin workflows."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Annotated, Any, cast

import typer
from rich.console import Console

from codetrials.git.repo import discover_repository
from codetrials.transactions.plans import FrozenTransactionPlan
from codetrials.twin.boundaries import boundary_summary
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

app = typer.Typer(help="Build and verify bounded Operational Twin models.")
model_app = typer.Typer(help="Import, compile, and review Operational Twin models.")
property_app = typer.Typer(help="Install, validate, and review property specifications.")
state_app = typer.Typer(help="Capture and inspect source-free operational state.")
app.add_typer(model_app, name="model")
app.add_typer(property_app, name="property")
app.add_typer(state_app, name="state")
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
