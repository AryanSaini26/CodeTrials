"""CLI handlers for cost summaries, ROI and measured overrides."""

from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console
from rich.table import Table

from codetrials.cost import CostBucket, ROIEntry
from codetrials.db import RunRepository
from codetrials.git.repo import GitError, run_git

cost_app = typer.Typer(help="Summarize cost and return-on-investment.")
console = Console()
error_console = Console(stderr=True)


def _history_repository() -> RunRepository:
    result = run_git(Path.cwd(), "rev-parse", "--show-toplevel")
    if result.returncode:
        raise GitError("command must be run inside a Git repository")
    return RunRepository(Path(result.stdout.strip()))


@cost_app.command("latest")
def cost_latest(
    identifier: Annotated[str, typer.Argument(help="Suite run ID or latest")] = "latest",
    by_agent: Annotated[
        bool, typer.Option("--by-agent", help="Break costs down by agent.")
    ] = False,
    by_task_type: Annotated[
        bool, typer.Option("--by-task-type", help="Break costs down by task tag.")
    ] = False,
    roi: Annotated[
        bool, typer.Option("--roi", help="Show cost-per-pass and passes-per-dollar.")
    ] = False,
) -> None:
    """Summarize the cost of a suite run, optionally by agent or task type."""
    from codetrials.cost import analyze_roi, summarize_costs

    try:
        history = _history_repository()
        suite = (
            history.get_latest_suite_run()
            if identifier == "latest"
            else history.get_suite_run(identifier)
        )
        if suite is None:
            raise ValueError("no matching suite run found")
        report = summarize_costs(history, suite.id)
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot summarize costs[/bold red]\n{error}")
        raise typer.Exit(code=2) from error

    console.print(
        f"[bold]Cost · {report.suite_name}[/bold]  total "
        f"${report.total_cost_usd:.4f} · coverage {report.coverage:.0%} "
        f"({report.runs_with_cost}/{report.total_runs} runs priced)"
    )
    if not by_agent and not by_task_type:
        by_agent = True
    if roi:
        roi_report = analyze_roi(report)
        if by_agent:
            _print_roi_table("By agent", roi_report.by_agent)
        if by_task_type:
            _print_roi_table("By task type", roi_report.by_task_type)
        if roi_report.best_value_agent is not None:
            console.print(f"Best value (lowest cost per pass): {roi_report.best_value_agent}")
        return
    if by_agent:
        _print_cost_table("By agent", report.by_agent)
    if by_task_type:
        _print_cost_table("By task type", report.by_task_type)


def _print_cost_table(title: str, buckets: tuple[CostBucket, ...]) -> None:
    table = Table(title=title)
    for column in ("Key", "Runs", "Priced", "Total", "Mean"):
        table.add_column(column)
    for bucket in buckets:
        mean = "—" if bucket.mean_cost_usd is None else f"${bucket.mean_cost_usd:.4f}"
        table.add_row(
            bucket.key,
            str(bucket.runs),
            str(bucket.runs_with_cost),
            f"${bucket.total_cost_usd:.4f}",
            mean,
        )
    console.print(table)


def _print_roi_table(title: str, entries: tuple[ROIEntry, ...]) -> None:
    table = Table(title=f"{title} (ROI)")
    for column in ("Key", "Runs", "Passed", "Total", "Cost/Pass", "Passes/$"):
        table.add_column(column)
    for entry in entries:
        cpp = "—" if entry.cost_per_pass_usd is None else f"${entry.cost_per_pass_usd:.4f}"
        ppd = "—" if entry.passes_per_usd is None else f"{entry.passes_per_usd:.2f}"
        table.add_row(
            entry.key,
            str(entry.runs),
            str(entry.passed_runs),
            f"${entry.total_cost_usd:.4f}",
            cpp,
            ppd,
        )
    console.print(table)


@cost_app.command("import")
def cost_import(
    costs_file: Annotated[
        Path,
        typer.Argument(exists=True, dir_okay=False, readable=True, help="JSON or CSV cost file."),
    ],
) -> None:
    """Import measured costs (run_id -> cost) into history, replacing estimates."""
    from codetrials.cost import apply_cost_overrides, parse_cost_file

    try:
        history = _history_repository()
        overrides = parse_cost_file(costs_file)
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot import costs[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if not overrides:
        error_console.print("[bold yellow]No cost entries found in file.[/bold yellow]")
        raise typer.Exit(code=1)
    result = apply_cost_overrides(history, overrides)
    console.print(
        f"Parsed {result.parsed}, applied {result.applied}, "
        f"missing {len(result.missing)} run ID(s)."
    )
    if result.missing:
        console.print("Unmatched run IDs: " + ", ".join(result.missing[:10]))
