"""Public command contracts survive extraction from the main CLI."""

from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.cost_cli import cost_app


def test_cost_subcommands_still_registered() -> None:
    runner = CliRunner()
    for command in ("latest", "import"):
        standalone = runner.invoke(cost_app, [command, "--help"])
        nested = runner.invoke(app, ["cost", command, "--help"])
        assert standalone.exit_code == nested.exit_code == 0
        assert command in nested.output
