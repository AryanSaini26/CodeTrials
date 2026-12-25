"""Top-level transaction conformance CLI."""

import typer
from rich.console import Console

from codetrials.transactions.conformance.suites import run_conformance_suites

app = typer.Typer(help="Run transaction participant and evidence conformance suites.")
run_app = typer.Typer(help="Run transaction conformance suites.")
app.add_typer(run_app, name="run")
console = Console()


@run_app.command("all")
def run_all_command() -> None:
    console.print_json(data=run_conformance_suites())

