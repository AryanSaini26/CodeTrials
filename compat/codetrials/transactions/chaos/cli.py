"""Top-level transaction chaos CLI."""

import typer
from rich.console import Console

from codetrials.transactions.chaos.scenarios import run_all_scenarios

app = typer.Typer(help="Run deterministic transaction fault and adversarial scenarios.")
run_app = typer.Typer(help="Run transaction chaos scenarios.")
app.add_typer(run_app, name="run")
console = Console()


@run_app.command("all")
def run_all_command() -> None:
    console.print_json(data=run_all_scenarios())

