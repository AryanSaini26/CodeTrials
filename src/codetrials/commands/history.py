from pathlib import Path
from typing import Annotated

import typer
from rich.table import Table

from codetrials.commands.shared import console, error_console, history_repository
from codetrials.config import ConfigError, load_suite
from codetrials.db import RunRepository
from codetrials.git.repo import GitError, run_git
from codetrials.orchestrator import RunOrchestrator
from codetrials.planner import PlanningError, build_plan
from codetrials.trace import (
    TraceParseError,
    build_timeline,
    format_elapsed,
    parse_trace,
)


def report_run(
    identifier: Annotated[str, typer.Argument(help="Run ID or latest")] = "latest",
) -> None:
    """Print the offline report path for a historical suite or agent run."""
    try:
        root_result = run_git(Path.cwd(), "rev-parse", "--show-toplevel")
        if root_result.returncode != 0:
            raise GitError("report must be run inside a Git repository")
        history = RunRepository(Path(root_result.stdout.strip()))
        if identifier == "latest":
            suite = history.get_latest_suite_run()
        else:
            suite = history.get_suite_run(identifier)
        if suite is not None:
            if suite.report_html_path is None:
                raise ValueError(f"suite run {suite.id} has no generated report")
            console.print(suite.report_html_path)
            return
        agent = history.get_agent_run(identifier)
        if agent is not None:
            console.print(str(Path(agent.artifact_directory) / "report.html"))
            return
        raise ValueError("no matching run found")
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot find report[/bold red]\n{error}")
        raise typer.Exit(code=2) from error


def show_run(
    identifier: Annotated[str, typer.Argument(help="Run ID or latest")] = "latest",
) -> None:
    """Show a historical suite or agent run."""
    try:
        history = history_repository()
        suite = (
            history.get_latest_suite_run()
            if identifier == "latest"
            else history.get_suite_run(identifier)
        )
        if suite is not None:
            console.print(f"[bold]{suite.suite_name}[/bold] · {suite.id}")
            console.print(
                f"Status: {suite.status} | Runs: {suite.total_runs} | "
                f"Average score: {suite.average_score:.2f}"
            )
            if suite.report_html_path:
                console.print(f"Report: {suite.report_html_path}")
            return
        agent = history.get_agent_run(identifier)
        if agent is None:
            raise ValueError("no matching run found")
        console.print(f"[bold]{agent.agent_name}[/bold] · {agent.run_id}")
        console.print(
            f"Task: {agent.task_id} | Status: {agent.status} | "
            f"Score: {agent.final_score:.2f} ({agent.grade})"
        )
        console.print(f"Artifacts: {agent.artifact_directory}")
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot show run[/bold red]\n{error}")
        raise typer.Exit(code=2) from error


def rerun(
    run_id: Annotated[str, typer.Argument(help="Agent run ID to rerun")],
    agent: Annotated[
        str | None,
        typer.Option("--agent", help="Rerun the same task with a different agent."),
    ] = None,
    allow_dirty: Annotated[
        bool, typer.Option("--allow-dirty", help="Allow a dirty source repository.")
    ] = False,
) -> None:
    """Rerun a stored agent attempt's task using its original suite."""
    try:
        history = history_repository()
        run = history.get_agent_run(run_id)
        if run is None:
            raise ValueError(f"no agent run found for {run_id!r}")
        suite_record = history.get_suite_run(run.suite_run_id)
        if suite_record is None or not suite_record.suite_path:
            raise ValueError("original suite path is unknown; cannot rerun")
        suite_path = Path(suite_record.suite_path)
        if not suite_path.is_file():
            raise ValueError(f"original suite file no longer exists: {suite_path}")
        suite = load_suite(suite_path)
        agent_name = agent or run.agent_name
        plan = build_plan(
            suite,
            suite_path=suite_path,
            selected_agents=(agent_name,),
            attempts_override=1,
        )
        plan = tuple(item for item in plan if item.task.id == run.task_id)
        if not plan:
            raise ValueError(
                f"task {run.task_id!r} is not in suite {suite.name!r} for agent {agent_name!r}"
            )
    except (GitError, ValueError, ConfigError, PlanningError) as error:
        error_console.print(f"[bold red]Cannot rerun[/bold red]\n{error}")
        raise typer.Exit(code=2) from error

    console.print(f"Rerunning {run.task_id} with {agent_name} (original: {run.run_id})")
    suite_result = RunOrchestrator().execute(
        plan, suite_name=suite.name, suite_path=suite_path, allow_dirty=allow_dirty
    )
    new_run = suite_result.runs[0]
    console.print(
        f"New run: {new_run.run_id} · {new_run.status} · "
        f"score {new_run.score.final_score:.2f} ({new_run.score.grade})"
    )
    console.print(f"Artifacts: {new_run.artifact_directory}")


def replay(
    identifier: Annotated[str, typer.Argument(help="Agent run ID or latest")] = "latest",
) -> None:
    """Replay a stored attempt's timeline and artifacts (no worktree needed)."""
    _render_timeline(identifier, heading="Replay")


def timeline(
    identifier: Annotated[str, typer.Argument(help="Agent run ID or latest")] = "latest",
) -> None:
    """Show the structured execution timeline for an agent attempt."""
    _render_timeline(identifier, heading="Timeline")


def _render_timeline(identifier: str, *, heading: str) -> None:
    try:
        history = history_repository()
        run = (
            history.get_latest_agent_run()
            if identifier == "latest"
            else history.get_agent_run(identifier)
        )
        if run is None:
            raise ValueError("no matching agent run found")
        trace_path = Path(run.artifact_directory) / "trace.jsonl"
        try:
            entries = build_timeline(parse_trace(trace_path))
        except TraceParseError as error:
            raise ValueError(
                f"trace unavailable for {run.run_id}; this run may predate v0.3 tracing"
            ) from error
        if not entries:
            raise ValueError(f"trace for {run.run_id} contains no events")
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot show {heading.lower()}[/bold red]\n{error}")
        raise typer.Exit(code=2) from error

    table = Table(title=f"{heading} · {run.agent_name} / {run.task_id} / attempt {run.attempt}")
    table.add_column("Elapsed", style="cyan", no_wrap=True)
    table.add_column("Event", style="bold")
    table.add_column("Summary")
    table.add_column("Artifacts")
    for entry in entries:
        table.add_row(
            format_elapsed(entry.elapsed_ms),
            entry.event.type,
            entry.summary,
            "\n".join(entry.artifact_paths) or "—",
        )
    console.print(table)
    artifact_paths = tuple(
        dict.fromkeys(path for entry in entries for path in entry.artifact_paths)
    )
    if artifact_paths:
        console.print("[bold]Artifacts[/bold]")
        for path in artifact_paths:
            console.print(f"  {path}", soft_wrap=True)
    console.print(f"Trace: {trace_path}")
