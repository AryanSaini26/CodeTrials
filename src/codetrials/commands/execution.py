from pathlib import Path
from typing import Annotated

import typer
from rich.table import Table

from codetrials.commands.shared import console, error_console, record_usage, resolve_sandbox
from codetrials.config import ConfigError, load_suite
from codetrials.orchestrator import RunOrchestrator
from codetrials.planner import PlanningError, build_plan


def validate_suite(
    suite_path: Annotated[
        Path,
        typer.Argument(exists=True, dir_okay=False, readable=True, resolve_path=True),
    ],
) -> None:
    """Validate a CodeTrials suite file."""
    try:
        suite = load_suite(suite_path)
    except ConfigError as error:
        error_console.print(f"[bold red]Invalid suite[/bold red]\n{error}")
        raise typer.Exit(code=2) from error

    table = Table(title=f"Suite: {suite.name}")
    table.add_column("Version")
    table.add_column("Repository")
    table.add_column("Agents", justify="right")
    table.add_column("Tasks", justify="right")
    table.add_row(suite.version, suite.repo.path, str(len(suite.agents)), str(len(suite.tasks)))
    console.print(table)
    console.print("[bold green]Suite is valid.[/bold green]")


def run_suite(
    suite_path: Annotated[
        Path,
        typer.Argument(exists=True, dir_okay=False, readable=True, resolve_path=True),
    ],
    agents: Annotated[
        list[str] | None,
        typer.Option("--agent", help="Agent name to run; repeat to select multiple."),
    ] = None,
    attempts: Annotated[
        int | None,
        typer.Option("--attempts", min=1, help="Override attempts for every agent/task."),
    ] = None,
    allow_dirty: Annotated[
        bool,
        typer.Option(
            "--allow-dirty",
            help="Allow a dirty source repository; runs still use committed content.",
        ),
    ] = False,
    keep_worktrees: Annotated[
        bool,
        typer.Option("--keep-worktrees", help="Preserve all evaluation worktrees."),
    ] = False,
    debug: Annotated[
        bool,
        typer.Option("--debug", help="Preserve worktrees for unsuccessful runs."),
    ] = False,
    trace: Annotated[
        bool,
        typer.Option("--trace/--no-trace", help="Record an attempt-level execution trace."),
    ] = True,
    sandbox: Annotated[
        str | None,
        typer.Option(
            "--sandbox",
            help="Execution sandbox: worktree (default), docker, or hardened-docker.",
        ),
    ] = None,
    parallel: Annotated[
        int,
        typer.Option("--parallel", min=1, max=64, help="Max concurrent agent runs."),
    ] = 1,
    record_commands: Annotated[
        bool,
        typer.Option(
            "--record-commands/--no-record-commands",
            help="Record git/network/package commands via PATH shims (worktree sandbox).",
        ),
    ] = False,
) -> None:
    """Run a task suite and generate audit reports."""
    try:
        suite = load_suite(suite_path)
        plan = build_plan(
            suite,
            suite_path=suite_path,
            selected_agents=tuple(agents or ()),
            attempts_override=attempts,
        )
        active_sandbox = resolve_sandbox(suite, sandbox)
    except (ConfigError, PlanningError, ValueError) as error:
        error_console.print(f"[bold red]Cannot run suite[/bold red]\n{error}")
        raise typer.Exit(code=2) from error

    suite_result = RunOrchestrator().execute(
        plan,
        suite_name=suite.name,
        suite_path=suite_path,
        allow_dirty=allow_dirty,
        keep_worktrees=keep_worktrees,
        debug=debug,
        trace=trace,
        sandbox=active_sandbox,
        parallel=parallel,
        record_commands=record_commands,
    )
    record_usage("agent_run_recorded", quantity=float(len(suite_result.runs)))
    table = Table(title=f"CodeTrials · {suite.name}")
    table.add_column("Agent")
    table.add_column("Task")
    table.add_column("Status")
    table.add_column("Score", justify="right")
    table.add_column("Grade", justify="center")
    table.add_column("Duration", justify="right")
    table.add_column("Report")
    report_paths: list[str] = []
    for result in suite_result.runs:
        report = (
            str(Path(result.artifact_directory, "report.html"))
            if result.artifact_directory
            else "—"
        )
        report_paths.append(report)
        table.add_row(
            result.agent_name,
            result.task_id,
            result.status,
            f"{result.score.final_score:.2f}",
            result.score.grade,
            f"{result.duration_ms} ms",
            report,
        )
    console.print(table)
    for report in report_paths:
        console.print(f"Report: {report}")

    if suite_result.status != "passed":
        raise typer.Exit(code=1)
