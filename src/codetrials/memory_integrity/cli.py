"""Typer foundation for v5.1 Memory Integrity workflows."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Annotated, Any, cast

import typer
from rich.console import Console

from codetrials.git.repo import discover_repository
from codetrials.memory_integrity.boundaries import boundary_summary
from codetrials.memory_integrity.objects.schema import MemoryObject
from codetrials.memory_integrity.objects.validation import validate_memory_object
from codetrials.memory_integrity.privacy import check_public_tree
from codetrials.memory_integrity.provenance.graph import build_provenance_graph
from codetrials.memory_integrity.reasons import reason_registry
from codetrials.memory_integrity.retrieval.context import ContextPack, verify_context_pack
from codetrials.memory_integrity.storage import MemoryWorkspace
from codetrials.memory_integrity.temporal.appraisal import evaluate_temporal
from codetrials.memory_integrity.writes import (
    build_write_receipt,
    evaluate_write,
    normalize_write_request,
)

app = typer.Typer(help="Protect persistent agent memory and causal context integrity.")
object_app = typer.Typer(help="Create and verify typed Memory Object artifacts.")
provenance_app = typer.Typer(help="Build and verify source-free memory provenance.")
temporal_app = typer.Typer(help="Evaluate bitemporal validity and freshness.")
write_app = typer.Typer(help="Evaluate persistent-memory writes before admission.")
context_app = typer.Typer(help="Build and verify signed source-free Context Packs.")
app.add_typer(object_app, name="object")
app.add_typer(provenance_app, name="provenance")
app.add_typer(temporal_app, name="temporal")
app.add_typer(write_app, name="write")
app.add_typer(context_app, name="context")
console = Console()


def _workspace() -> MemoryWorkspace:
    repository = discover_repository(Path.cwd(), allow_dirty=True)
    return MemoryWorkspace(repository.root)


@app.command("init")
def init_command(
    profile: Annotated[str, typer.Option("--profile")] = "fixture",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Initialize the contained, source-free Memory Integrity workspace."""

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


@app.command("boundaries")
def boundaries_command() -> None:
    console.print_json(data=boundary_summary())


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


@object_app.command("verify")
def object_verify_command(path: Annotated[Path, typer.Argument()]) -> None:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        memory = MemoryObject.model_validate(payload)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        raise typer.BadParameter(f"invalid Memory Object: {exc}") from exc
    result = validate_memory_object(memory)
    console.print_json(data=result.to_dict())
    if result.status != "verified":
        raise typer.Exit(1)


@provenance_app.command("graph")
def provenance_graph_command(
    memory_path: Annotated[Path, typer.Option("--memory")],
    out: Annotated[Path, typer.Option("--out")],
) -> None:
    workspace = _workspace()
    memory = MemoryObject.model_validate_json(memory_path.read_text(encoding="utf-8"))
    graph = build_provenance_graph((memory,))
    destination = workspace.resolve_output(out)
    workspace.write_public_json(
        destination.relative_to(workspace.root).as_posix(), graph.model_dump(mode="json")
    )
    console.print_json(data=graph.model_dump(mode="json"))


@temporal_app.command("evaluate")
def temporal_evaluate_command(
    memory_path: Annotated[Path, typer.Option("--memory")],
    at: Annotated[str, typer.Option("--at")],
) -> None:
    memory = MemoryObject.model_validate_json(memory_path.read_text(encoding="utf-8"))
    console.print_json(data=evaluate_temporal(memory, at=at).model_dump(mode="json"))


@write_app.command("evaluate")
def write_evaluate_command(
    source: Annotated[Path, typer.Option("--from")],
    out: Annotated[Path, typer.Option("--out")],
) -> None:
    payload: object = json.loads(source.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise typer.BadParameter("write request must be a JSON object")
    request = normalize_write_request(cast("dict[str, object]", payload))
    evaluation = evaluate_write(request)
    receipt = build_write_receipt(
        request=request,
        evaluation=evaluation,
        issued_at=request.requested_at,
    )
    workspace = _workspace()
    destination = workspace.resolve_output(out)
    workspace.write_public_json(
        destination.relative_to(workspace.root).as_posix(), receipt.model_dump(mode="json")
    )
    console.print_json(data=receipt.model_dump(mode="json"))


@context_app.command("verify")
def context_verify_command(path: Annotated[Path, typer.Argument()]) -> None:
    pack = ContextPack.model_validate_json(path.read_text(encoding="utf-8"))
    result = {"status": "verified" if verify_context_pack(pack) else "failed"}
    console.print_json(data=result)
    if result["status"] != "verified":
        raise typer.Exit(1)
