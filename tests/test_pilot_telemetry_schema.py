from __future__ import annotations

import json
from pathlib import Path
from typing import cast

from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.pilot.telemetry_schema import (
    SCHEMA_CATEGORIES,
    SCHEMA_VERSION,
    build_schema,
    explain_schema,
    load_schema,
    validate_schema,
    write_schema,
)


def test_telemetry_schema_exports_and_validates(tmp_path: Path) -> None:
    out = tmp_path / "telemetry-schema.json"
    schema = write_schema(out)

    assert schema["schema_version"] == SCHEMA_VERSION
    assert validate_schema(load_schema(out)) == []
    assert set(SCHEMA_CATEGORIES) <= set(cast(list[object], schema["categories"]))


def test_telemetry_schema_validation_reports_missing_category() -> None:
    schema = build_schema()
    schema["categories"] = ["github_event"]

    errors = validate_schema(schema)

    assert any("missing categories" in error for error in errors)


def test_telemetry_schema_validation_requires_event_shapes() -> None:
    schema = build_schema()
    schema["event_shapes"] = {}

    errors = validate_schema(schema)

    assert any("mcp_event shape" in error for error in errors)


def test_telemetry_schema_explain_mentions_version_and_categories() -> None:
    explanation = explain_schema(build_schema())

    assert SCHEMA_VERSION in explanation
    assert "source-free event categories" in explanation


def test_pilot_telemetry_schema_cli_export_validate_explain(tmp_path: Path) -> None:
    runner = CliRunner()
    out = tmp_path / "telemetry-schema.json"

    export = runner.invoke(
        app,
        ["pilot", "telemetry", "schema", "export", "--out", str(out)],
    )
    assert export.exit_code == 0, export.output

    validate = runner.invoke(app, ["pilot", "telemetry", "schema", "validate", str(out)])
    assert validate.exit_code == 0, validate.output

    explain = runner.invoke(app, ["pilot", "telemetry", "schema", "explain", str(out)])
    assert explain.exit_code == 0, explain.output
    assert "source-free event categories" in explain.output

    payload = json.loads(out.read_text(encoding="utf-8"))
    assert payload["schema_version"] == SCHEMA_VERSION
