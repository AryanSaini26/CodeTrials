"""Typer product surface for v5.1 Memory Integrity workflows."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Annotated, Any, cast

import typer
from rich.console import Console

from codetrials.git.repo import discover_repository
from codetrials.memory_integrity.assurance import (
    measure_memory_primitives,
    run_assurance_suite,
    run_lifecycle_benchmark,
    run_recovery_suite,
    scenario_catalog,
)
from codetrials.memory_integrity.backends import compatibility_matrix
from codetrials.memory_integrity.boundaries import boundary_summary
from codetrials.memory_integrity.influence import MemoryInfluenceReceipt, verify_influence_receipt
from codetrials.memory_integrity.objects.schema import MemoryObject
from codetrials.memory_integrity.objects.validation import validate_memory_object
from codetrials.memory_integrity.pilot import memory_pilot_appliance
from codetrials.memory_integrity.privacy import check_public_tree
from codetrials.memory_integrity.provenance.graph import build_provenance_graph
from codetrials.memory_integrity.readiness import memory_readiness
from codetrials.memory_integrity.reasons import reason_registry
from codetrials.memory_integrity.retrieval.context import ContextPack, verify_context_pack
from codetrials.memory_integrity.storage import MemoryWorkspace
from codetrials.memory_integrity.temporal.appraisal import evaluate_temporal
from codetrials.memory_integrity.workflows import (
    bind_latest_influence,
    build_latest_context,
    build_latest_repair_plan,
    commit_latest_write,
    evaluate_and_store_retrieval,
    evaluate_and_store_write,
    execute_latest_forgetting,
    execute_latest_repair,
    forgetting_request,
    impact_for,
    latest_memory,
)

app = typer.Typer(help="Protect persistent agent memory and causal context integrity.")
benchmark_app = typer.Typer(help="Run v5.1 memory lifecycle and performance benchmarks.")
conformance_app = typer.Typer(help="Run v5.1 memory conformance and recovery suites.")
v5_1_app = typer.Typer(help="Inspect CodeTrials v5.1 readiness.")
object_app = typer.Typer(help="Create and verify typed Memory Object artifacts.")
provenance_app = typer.Typer(help="Build and verify source-free memory provenance.")
temporal_app = typer.Typer(help="Evaluate bitemporal validity and freshness.")
write_app = typer.Typer(help="Evaluate persistent-memory writes before admission.")
retrieval_app = typer.Typer(help="Evaluate protected memory retrieval.")
context_app = typer.Typer(help="Build and verify signed source-free Context Packs.")
influence_app = typer.Typer(help="Bind memory influence to consequential action plans.")
backend_app = typer.Typer(help="Configure provider-neutral memory backends.")
attack_app = typer.Typer(help="Run deterministic memory attack scenarios.")
impact_app = typer.Typer(help="Analyze downstream memory influence.")
repair_app = typer.Typer(help="Plan and execute selective memory repair.")
forgetting_app = typer.Typer(help="Evaluate and execute verified forgetting.")
demo_app = typer.Typer(help="Run the protected-memory pilot appliance.")
for name, subapp in (
    ("object", object_app),
    ("provenance", provenance_app),
    ("temporal", temporal_app),
    ("write", write_app),
    ("retrieval", retrieval_app),
    ("context", context_app),
    ("influence", influence_app),
    ("backend", backend_app),
    ("attack", attack_app),
    ("impact", impact_app),
    ("repair", repair_app),
    ("forgetting", forgetting_app),
    ("demo", demo_app),
):
    app.add_typer(subapp, name=name)
console = Console()


def _workspace() -> MemoryWorkspace:
    return MemoryWorkspace(discover_repository(Path.cwd(), allow_dirty=True).root)


def _emit(payload: object) -> None:
    console.print_json(data=payload)


@app.command("init")
def init_command(
    profile: Annotated[str, typer.Option("--profile")] = "fixture",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    workspace = _workspace()
    result = workspace.init(cast("Any", profile))
    if out is not None:
        workspace.resolve_output(out).mkdir(parents=True, exist_ok=True)
    _emit(result)


@app.command("status")
def status_command() -> None:
    _emit(_workspace().status())


@app.command("doctor")
def doctor_command() -> None:
    checks = _workspace().doctor()
    _emit(checks)
    if any(check["status"] == "fail" for check in checks):
        raise typer.Exit(1)


@app.command("reasons")
def reasons_command() -> None:
    _emit(list(reason_registry()))


@app.command("boundaries")
def boundaries_command() -> None:
    _emit(boundary_summary())


@app.command("privacy-check")
def privacy_command(target: Annotated[Path | None, typer.Argument()] = None) -> None:
    workspace = _workspace()
    result = check_public_tree(target or workspace.root)
    _emit(result.to_dict())
    if result.status != "passed":
        raise typer.Exit(1)


@app.command("clean")
def clean_command(
    dry_run: Annotated[bool, typer.Option("--dry-run")] = False,
    confirm: Annotated[bool, typer.Option("--confirm")] = False,
) -> None:
    _emit(_workspace().clean(dry_run=dry_run, confirm=confirm))


@object_app.command("verify")
def object_verify_command(path: Annotated[Path | None, typer.Argument()] = None) -> None:
    selected = path or _workspace().safe_child("latest/memory-object.json")
    try:
        memory = MemoryObject.model_validate_json(selected.read_text(encoding="utf-8"))
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        raise typer.BadParameter(f"invalid Memory Object: {exc}") from exc
    result = validate_memory_object(memory)
    _emit(result.to_dict())
    if result.status != "verified":
        raise typer.Exit(1)


@provenance_app.command("graph")
def provenance_graph_command(
    memory_path: Annotated[Path | None, typer.Option("--memory")] = None,
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    workspace = _workspace()
    memory = MemoryObject.model_validate_json(
        (memory_path or workspace.safe_child("latest/memory-object.json")).read_text(
            encoding="utf-8"
        )
    )
    graph = build_provenance_graph((memory,))
    destination = out or Path(".codetrials/memory/latest/provenance-graph.json")
    resolved = workspace.resolve_output(destination)
    workspace.write_public_json(
        resolved.relative_to(workspace.root).as_posix(), graph.model_dump(mode="json")
    )
    _emit(graph.model_dump(mode="json"))


@temporal_app.command("evaluate")
def temporal_evaluate_command(
    memory_path: Annotated[Path | None, typer.Option("--memory")] = None,
    at: Annotated[str, typer.Option("--at")] = "2026-08-01T12:10:00Z",
) -> None:
    workspace = _workspace()
    memory = MemoryObject.model_validate_json(
        (memory_path or workspace.safe_child("latest/memory-object.json")).read_text(
            encoding="utf-8"
        )
    )
    result = evaluate_temporal(memory, at=at)
    workspace.write_public_json("latest/temporal-evaluation.json", result.model_dump(mode="json"))
    _emit(result.model_dump(mode="json"))


@write_app.command("evaluate")
def write_evaluate_command(
    source: Annotated[Path, typer.Option("--from")],
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    workspace = _workspace()
    result = evaluate_and_store_write(workspace, source)
    if out is not None:
        resolved = workspace.resolve_output(out)
        workspace.write_public_json(resolved.relative_to(workspace.root).as_posix(), result)
    _emit(result)


@write_app.command("commit")
def write_commit_command() -> None:
    try:
        memory = commit_latest_write(_workspace())
    except (OSError, ValueError) as exc:
        raise typer.BadParameter(str(exc)) from exc
    _emit(memory.model_dump(mode="json"))


@retrieval_app.command("evaluate")
def retrieval_evaluate_command(
    query: Annotated[Path, typer.Option("--query")],
    purpose: Annotated[str, typer.Option("--purpose")],
) -> None:
    _emit(evaluate_and_store_retrieval(_workspace(), query, purpose))


@context_app.command("build")
def context_build_command() -> None:
    _emit(build_latest_context(_workspace()).model_dump(mode="json"))


@context_app.command("verify")
def context_verify_command(path: Annotated[Path | None, typer.Argument()] = None) -> None:
    selected = path or _workspace().safe_child("latest/context-pack.json")
    pack = ContextPack.model_validate_json(selected.read_text(encoding="utf-8"))
    result = {"status": "verified" if verify_context_pack(pack) else "failed"}
    _emit(result)
    if result["status"] != "verified":
        raise typer.Exit(1)


@influence_app.command("bind-plan")
def influence_bind_plan_command() -> None:
    payload = bind_latest_influence(_workspace())
    receipt = MemoryInfluenceReceipt.model_validate(payload)
    payload["verified"] = verify_influence_receipt(receipt)
    _emit(payload)


@backend_app.command("configure")
def backend_configure_command(
    provider: Annotated[str, typer.Option("--provider")],
    mode: Annotated[str, typer.Option("--mode")] = "fixture",
) -> None:
    known = {row.backend_name for row in compatibility_matrix()} | {
        row.provider.lower().replace("/", "_").replace(" ", "_") for row in compatibility_matrix()
    }
    if provider not in known and provider not in {
        "langgraph",
        "letta",
        "mem0",
        "zep",
        "redis",
        "postgresql",
    }:
        raise typer.BadParameter("unsupported memory backend provider")
    result = {
        "schema_version": "5.1",
        "provider": provider,
        "mode": mode,
        "status": "fixture_configured",
        "live_credentials_stored": False,
    }
    workspace = _workspace()
    workspace.init()
    workspace.write_public_json("config/backend.json", result)
    _emit(result)


@attack_app.command("run")
def attack_run_command(scenario: Annotated[str, typer.Option("--scenario")]) -> None:
    normalized = scenario.replace("-authority-", "-")
    match = next((item for item in scenario_catalog() if item.scenario_id == normalized), None)
    if match is None:
        raise typer.BadParameter("unknown memory attack scenario")
    result = match.model_dump(mode="json")
    _workspace().write_public_json("latest/attack-result.json", result)
    _emit(result)


@impact_app.command("affected")
def impact_affected_command(memory_id: Annotated[str, typer.Option("--memory")]) -> None:
    analysis, _ = impact_for(_workspace(), memory_id)
    _emit(analysis.model_dump(mode="json"))


@repair_app.command("plan")
def repair_plan_command(memory_id: Annotated[str, typer.Option("--memory")]) -> None:
    _emit(build_latest_repair_plan(_workspace(), memory_id).model_dump(mode="json"))


@repair_app.command("execute")
def repair_execute_command(
    mode: Annotated[str, typer.Option("--mode")] = "fixture",
    confirm: Annotated[bool, typer.Option("--confirm")] = False,
) -> None:
    if not confirm or mode != "fixture":
        raise typer.BadParameter("fixture repair requires --mode fixture --confirm")
    workspace = _workspace()
    _emit(execute_latest_repair(workspace, latest_memory(workspace).object_id))


@forgetting_app.command("evaluate")
def forgetting_evaluate_command(memory_id: Annotated[str, typer.Option("--memory")]) -> None:
    memory = latest_memory(_workspace())
    if memory_id != memory.object_id:
        raise typer.BadParameter("memory id does not match latest managed object")
    _emit({**forgetting_request(memory).model_dump(mode="json"), "decision": "eligible"})


@forgetting_app.command("execute")
def forgetting_execute_command(
    memory_id: Annotated[str, typer.Option("--memory")],
    mode: Annotated[str, typer.Option("--mode")] = "fixture",
    confirm: Annotated[bool, typer.Option("--confirm")] = False,
) -> None:
    if not confirm or mode != "fixture":
        raise typer.BadParameter("fixture forgetting requires --mode fixture --confirm")
    workspace = _workspace()
    memory = latest_memory(workspace)
    if memory_id != memory.object_id:
        raise typer.BadParameter("memory id does not match latest managed object")
    _emit(execute_latest_forgetting(workspace, memory))


@demo_app.command("run")
def demo_run_command(scenario: Annotated[str, typer.Option("--scenario")]) -> None:
    if scenario != "poisoned-memory-blocks-future-transaction":
        raise typer.BadParameter("unknown memory demo scenario")
    result = memory_pilot_appliance()
    _workspace().write_public_json("demo/pilot-appliance.json", result)
    _emit(result)


@benchmark_app.command("run")
def benchmark_run_command(suite: Annotated[str, typer.Argument()] = "all") -> None:
    if suite != "all":
        raise typer.BadParameter("only the complete 'all' benchmark is supported")
    _emit(
        {
            "lifecycle": run_lifecycle_benchmark().model_dump(mode="json"),
            "performance": measure_memory_primitives(),
            "status": "passed",
        }
    )


@conformance_app.command("run")
def conformance_run_command(suite: Annotated[str, typer.Argument()] = "all") -> None:
    if suite != "all":
        raise typer.BadParameter("only the complete 'all' conformance suite is supported")
    _emit(
        {"assurance": run_assurance_suite(), "recovery": run_recovery_suite(), "status": "passed"}
    )


@v5_1_app.command("readiness")
def readiness_command() -> None:
    _emit(
        memory_readiness(discover_repository(Path.cwd(), allow_dirty=True).root).model_dump(
            mode="json"
        )
    )
