"""The common suite workflow. No dependency on the full command catalog."""

import json
from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console
from rich.table import Table

from codetrials.analysis import (
    compare_suite,
)
from codetrials.config import ConfigError, load_suite
from codetrials.db import RunRepository
from codetrials.export import export_static_site
from codetrials.git.repo import GitError, run_git
from codetrials.orchestrator import RunOrchestrator
from codetrials.planner import PlanningError, build_plan
from codetrials.runtime import CommandRunner
from codetrials.sandbox import Sandbox, create_sandbox
from codetrials.schemas import SandboxConfig, SuiteConfig
from codetrials.trace import (
    TraceParseError,
    build_timeline,
    format_elapsed,
    parse_trace,
)

console = Console()
error_console = Console(stderr=True)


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
    _record_usage("agent_run_recorded", quantity=float(len(suite_result.runs)))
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
        history = _history_repository()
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
        history = _history_repository()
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
        history = _history_repository()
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


def differential(
    identifier: Annotated[str, typer.Argument(help="Agent run ID or latest")] = "latest",
) -> None:
    """Show differential probe results comparing the agent to the reference."""

    try:
        history = _history_repository()
        run = (
            history.get_latest_agent_run()
            if identifier == "latest"
            else history.get_agent_run(identifier)
        )
        if run is None:
            raise ValueError("no matching agent run found")
        path = Path(run.artifact_directory) / "verify" / "differential.json"
        if not path.is_file():
            raise ValueError(
                f"no differential results for {run.run_id}; "
                "the task needs a reference_ref and differential probes"
            )
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot show differential[/bold red]\n{error}")
        raise typer.Exit(code=2) from error

    table = Table(title=f"Differential · {run.agent_name} / {run.task_id}")
    for column in ("Probe", "Visibility", "Result", "Diverged fields"):
        table.add_column(column)
    for probe in payload.get("probes", []):
        diverged = probe.get("diverged")
        result = "[red]diverged[/red]" if diverged else "[green]matches[/green]"
        table.add_row(
            str(probe.get("name")),
            str(probe.get("visibility")),
            result,
            ", ".join(probe.get("divergence_fields", [])) or "—",
        )
    console.print(table)
    console.print(
        f"Reference: {payload.get('reference_ref')} · "
        f"divergences: {payload.get('divergence_count', 0)} "
        f"(hidden: {payload.get('hidden_divergence_count', 0)})"
    )


def compare_agents(
    identifier: Annotated[str, typer.Argument(help="Suite run ID or latest")] = "latest",
    task: Annotated[
        str | None,
        typer.Option("--task", help="Compare only attempts for this task ID."),
    ] = None,
    agents: Annotated[
        str | None,
        typer.Option("--agents", help="Comma-separated agent names to compare."),
    ] = None,
) -> None:
    """Compare persisted agent attempts for a suite run."""
    try:
        history = _history_repository()
        suite = (
            history.get_latest_suite_run()
            if identifier == "latest"
            else history.get_suite_run(identifier)
        )
        if suite is None:
            raise ValueError("no matching suite run found")
        selected = tuple(name.strip() for name in (agents or "").split(",") if name.strip())
        comparison = compare_suite(
            history,
            suite.id,
            task_id=task,
            agent_names=selected,
        )
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot compare agents[/bold red]\n{error}")
        raise typer.Exit(code=2) from error

    table = Table(title=f"Agent comparison · {comparison.suite_name}")
    for column in (
        "Rank",
        "Agent",
        "Attempts",
        "Pass Rate",
        "Mean / Median",
        "Best / Worst",
        "Risk",
        "Avg Time",
        "Cost",
        "Verdict",
    ):
        table.add_column(column)
    for item in comparison.agents:
        table.add_row(
            str(item.rank),
            item.agent_name,
            str(item.attempts),
            f"{item.pass_rate:.0%}",
            f"{item.mean_score:.2f} / {item.median_score:.2f}",
            f"{item.best_score:.2f} / {item.worst_score:.2f}",
            f"{item.risk_level} ({item.average_risk_penalty:.2f})",
            f"{item.mean_duration_ms:.0f} ms",
            "—" if item.known_cost_usd is None else f"${item.known_cost_usd:.4f}",
            item.verdict,
        )
    console.print(table)
    if comparison.recommended_agent is None:
        console.print("Recommendation: none (no unblocked agent has a passing attempt)")
    else:
        console.print(f"Recommendation: {comparison.recommended_agent}")


def export_suite(
    identifier: Annotated[str, typer.Argument(help="Suite run ID or latest")] = "latest",
    static_site: Annotated[
        Path | None,
        typer.Option("--static-site", help="Empty destination directory for offline export."),
    ] = None,
    fmt: Annotated[
        str | None,
        typer.Option("--format", help="sarif|junit|csv|splunk-hec|datadog-event"),
    ] = None,
    out: Annotated[Path | None, typer.Option("--out", help="Output file for --format.")] = None,
) -> None:
    """Export a suite report: a sanitized static site or an enterprise format."""
    try:
        history = _history_repository()
        suite = (
            history.get_latest_suite_run()
            if identifier == "latest"
            else history.get_suite_run(identifier)
        )
        if suite is None:
            raise ValueError("no matching suite run found")
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot export[/bold red]\n{error}")
        raise typer.Exit(code=2) from error

    if fmt is not None:
        from codetrials.export_formats import render_suite_export

        try:
            text = render_suite_export(history, suite.id, fmt)
        except ValueError as error:
            error_console.print(f"[bold red]Cannot export[/bold red]\n{error}")
            raise typer.Exit(code=2) from error
        if out is not None:
            out.write_text(text, encoding="utf-8")
            console.print(f"Wrote {fmt} export to {out}.")
        else:
            console.print(text)
        return

    if static_site is None:
        error_console.print("[bold red]Provide --format or --static-site[/bold red]")
        raise typer.Exit(code=2)
    try:
        result = export_static_site(history, suite.id, static_site)
    except (ValueError, OSError) as error:
        error_console.print(f"[bold red]Cannot export static site[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Static site: {result.destination / 'index.html'}")
    console.print(f"Exported {len(result.files)} sanitized file(s).")


def resolve_sandbox(suite: SuiteConfig, override: str | None) -> Sandbox:
    config: SandboxConfig = suite.sandbox
    if override is not None:
        if override not in ("worktree", "docker", "hardened-docker"):
            raise ValueError(
                f"unknown sandbox {override!r}; use worktree, docker, or hardened-docker"
            )
        config = config.model_copy(update={"type": override})
    if config.type in ("docker", "hardened-docker"):
        from codetrials.sandbox import docker_available

        if not docker_available():
            raise ValueError(
                f"{config.type} sandbox requested but Docker is not available; "
                "start Docker or use --sandbox worktree"
            )
    return create_sandbox(config, CommandRunner())


def _history_repository() -> RunRepository:
    return RunRepository(_repo_root())


def _repo_root() -> Path:
    root_result = run_git(Path.cwd(), "rev-parse", "--show-toplevel")
    if root_result.returncode != 0:
        raise GitError("command must be run inside a Git repository")
    return Path(root_result.stdout.strip())


def _record_usage(event_type: str, *, quantity: float = 1.0) -> None:
    """Record a usage event; never let metering failures break a command."""
    try:
        from codetrials.usage import UsageStore

        UsageStore(_repo_root()).record(event_type, quantity=quantity)
    except Exception:
        pass


def register(app: typer.Typer) -> None:
    app.command("validate")(validate_suite)
    app.command("run")(run_suite)
    app.command("report")(report_run)
    app.command("show")(show_run)
    app.command("rerun")(rerun)
    app.command("replay")(replay)
    app.command("timeline")(timeline)
    app.command("differential")(differential)
    app.command("compare")(compare_agents)
    app.command("export")(export_suite)
