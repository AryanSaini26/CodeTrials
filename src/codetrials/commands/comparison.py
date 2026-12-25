import json
from pathlib import Path
from typing import Annotated

import typer
from rich.table import Table

from codetrials.analysis import (
    compare_suite,
)
from codetrials.commands.shared import (
    console,
    error_console,
    history_repository,
)
from codetrials.export import export_static_site
from codetrials.git.repo import GitError


def differential(
    identifier: Annotated[str, typer.Argument(help="Agent run ID or latest")] = "latest",
) -> None:
    """Show differential probe results comparing the agent to the reference."""

    try:
        history = history_repository()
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
        history = history_repository()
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
        history = history_repository()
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
