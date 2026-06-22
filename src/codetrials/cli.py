"""CodeTrials command-line interface."""

from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console
from rich.table import Table

from codetrials.config import ConfigError, load_suite

app = typer.Typer(
    name="codetrials",
    help="Evaluate coding agents against repository-native checks.",
    no_args_is_help=True,
)
console = Console()
error_console = Console(stderr=True)


@app.callback()
def main() -> None:
    """Evaluate coding agents against repository-native checks."""


@app.command("validate")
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
