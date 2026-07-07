from __future__ import annotations

import json
from pathlib import Path
from typing import cast

from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.pilot.mcp import (
    build_sensor_config,
    explain_sensor_config,
    load_sensor_config,
    sensor_modes,
    validate_sensor_config,
    write_sensor_config,
)


def test_mcp_sensor_config_modes_validate(tmp_path: Path) -> None:
    for mode in sensor_modes():
        path = tmp_path / f"{mode}.json"
        config = write_sensor_config(path, mode)
        assert config["mode"] == mode
        assert validate_sensor_config(load_sensor_config(path)) == []
        assert "source-free" in explain_sensor_config(config)


def test_mcp_sensor_observe_is_default_and_proxy_is_explicit() -> None:
    observe = build_sensor_config()
    proxy = build_sensor_config("proxy")

    assert observe["mode"] == "observe"
    assert observe["default"] is True
    assert observe["proxy_mutation_enabled"] is False
    assert proxy["mode"] == "proxy"
    assert proxy["default"] is False
    assert proxy["proxy_mutation_enabled"] is True


def test_mcp_sensor_rejects_invalid_privacy() -> None:
    config = build_sensor_config("observe")
    config["raw_tool_inputs"] = "allowed"

    assert any("raw_tool_inputs" in error for error in validate_sensor_config(config))


def test_mcp_sensor_cli_generate_validate_explain(tmp_path: Path) -> None:
    runner = CliRunner()
    out = tmp_path / "mcp-sensor-config.json"

    result = runner.invoke(
        app,
        ["pilot", "mcp", "sensor-config", "--mode", "observe", "--out", str(out)],
    )
    assert result.exit_code == 0, result.output
    payload = cast("dict[str, object]", json.loads(out.read_text(encoding="utf-8")))
    assert payload["mode"] == "observe"

    validate = runner.invoke(app, ["pilot", "mcp", "sensor-config", "validate", str(out)])
    assert validate.exit_code == 0, validate.output
    explain = runner.invoke(app, ["pilot", "mcp", "sensor-config", "explain", str(out)])
    assert explain.exit_code == 0, explain.output
    assert "Observe mode" in explain.output
