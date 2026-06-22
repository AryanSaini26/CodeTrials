from pathlib import Path

from typer.testing import CliRunner

from codetrials.cli import app

FIXTURES = Path(__file__).parent / "fixtures"
runner = CliRunner()


def test_help_lists_validate_command() -> None:
    result = runner.invoke(app, ["--help"])

    assert result.exit_code == 0
    assert "validate" in result.stdout


def test_validate_accepts_valid_suite() -> None:
    result = runner.invoke(app, ["validate", str(FIXTURES / "valid-suite.yaml")])

    assert result.exit_code == 0
    assert "Suite is valid" in result.stdout
    assert "validation-fixture" in result.stdout


def test_validate_rejects_invalid_suite(tmp_path: Path) -> None:
    suite_path = tmp_path / "invalid.yaml"
    suite_path.write_text("version: '0.1'\nname: broken\n", encoding="utf-8")

    result = runner.invoke(app, ["validate", str(suite_path)])

    assert result.exit_code == 2
    assert "Invalid suite" in result.stderr
