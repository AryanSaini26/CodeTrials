"""MCP observe/proxy sensor configuration for Production Pilot Runtime."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Literal, cast

McpSensorMode = Literal["observe", "proxy", "disabled", "fixture"]


def sensor_modes() -> tuple[McpSensorMode, ...]:
    return ("observe", "proxy", "disabled", "fixture")


def build_sensor_config(mode: McpSensorMode = "observe") -> dict[str, object]:
    if mode not in sensor_modes():
        raise ValueError("unsupported MCP sensor mode")
    return {
        "schema_version": "2.7",
        "mode": mode,
        "default": mode == "observe",
        "external_calls": False,
        "raw_tool_inputs": "forbidden",
        "raw_tool_outputs": "forbidden",
        "secrets": "forbidden",
        "storage": "source-free",
        "proxy_mutation_enabled": mode == "proxy",
        "note": "Proxy mode is generated only when explicitly requested; observe is the default.",
    }


def write_sensor_config(path: Path, mode: McpSensorMode = "observe") -> dict[str, object]:
    config = build_sensor_config(mode)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(config, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return config


def load_sensor_config(path: Path) -> dict[str, object]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("MCP sensor config must be a JSON object")
    return cast("dict[str, object]", payload)


def validate_sensor_config(config: dict[str, object]) -> list[str]:
    errors: list[str] = []
    mode = config.get("mode")
    if mode not in sensor_modes():
        errors.append("mode must be observe, proxy, disabled, or fixture")
    if config.get("raw_tool_inputs") != "forbidden":
        errors.append("raw_tool_inputs must be forbidden")
    if config.get("raw_tool_outputs") != "forbidden":
        errors.append("raw_tool_outputs must be forbidden")
    if config.get("secrets") != "forbidden":
        errors.append("secrets must be forbidden")
    if config.get("storage") != "source-free":
        errors.append("storage must be source-free")
    if config.get("external_calls") is not False:
        errors.append("external_calls must be false for local pilot config")
    return errors


def explain_sensor_config(config: dict[str, object]) -> str:
    mode = str(config.get("mode", "unknown"))
    lines = [
        "# MCP sensor config",
        "",
        f"Mode: {mode}",
        "Privacy: source-free; raw tool inputs, outputs, and secrets are forbidden.",
    ]
    if mode == "observe":
        lines.append("Observe mode records categories and hashes without proxying tool calls.")
    elif mode == "proxy":
        lines.append("Proxy mode is explicit and intended for controlled pilot instrumentation.")
    elif mode == "disabled":
        lines.append("Disabled mode keeps MCP ingestion off.")
    elif mode == "fixture":
        lines.append("Fixture mode is for deterministic local tests and demos.")
    return "\n".join(lines) + "\n"
