"""Register the ten suite commands. Keep optional experiments out of this import path."""

import typer

from codetrials.commands.comparison import compare_agents, differential, export_suite
from codetrials.commands.execution import run_suite, validate_suite
from codetrials.commands.history import replay, report_run, rerun, show_run, timeline
from codetrials.commands.shared import resolve_sandbox as resolve_sandbox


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
