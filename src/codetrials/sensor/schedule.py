"""Schedule and external runner templates (Phase 20).

Generates schedule configs and a GitHub Actions workflow template for running the sensor pipeline
on a cadence. CodeTrials makes no background-execution promise — scheduling is delegated to an
external runner (cron, CI, or a scheduler).
"""

from __future__ import annotations

from typing import cast

from codetrials.sensor.common import hash_obj

CADENCES: tuple[str, ...] = ("hourly", "daily", "weekly", "monthly")

_CRON: dict[str, str] = {
    "hourly": "0 * * * *",
    "daily": "0 6 * * *",
    "weekly": "0 6 * * 1",
    "monthly": "0 6 1 * *",
}


def build_schedule(cadence: str) -> dict[str, object]:
    if cadence not in CADENCES:
        return {"valid": False, "error": "unknown_cadence", "cadence": cadence}
    return {
        "valid": True,
        "cadence": cadence,
        "cron": _CRON[cadence],
        "runner": "external",
        "note": "CodeTrials does not run this in the background; wire it to an external scheduler.",
        "steps": [
            "sensor init", "sensor github ingest-fixture", "sensor mcp ingest-fixture",
            "sensor ci ingest-fixture", "sensor normalize", "sensor store", "sensor export",
            "sensor replay", "sensor proof latest", "sensor report"],
        "schedule_hash": hash_obj({"cadence": cadence, "cron": _CRON[cadence]}),
    }


def validate_schedule(config: object) -> tuple[bool, list[str]]:
    errors: list[str] = []
    if not isinstance(config, dict):
        return False, ["schedule is not a mapping"]
    data = cast("dict[str, object]", config)
    if data.get("cadence") not in CADENCES:
        errors.append("cadence must be one of hourly/daily/weekly/monthly")
    if not data.get("cron"):
        errors.append("missing cron expression")
    return (not errors), errors


def github_actions_workflow(cadence: str = "daily") -> str:
    cron = _CRON.get(cadence, _CRON["daily"])
    return (
        "name: CodeTrials Sensor\n"
        "on:\n"
        "  schedule:\n"
        f"    - cron: '{cron}'\n"
        "  workflow_dispatch: {}\n"
        "permissions:\n"
        "  contents: read\n"
        "jobs:\n"
        "  sensor:\n"
        "    runs-on: ubuntu-latest\n"
        "    steps:\n"
        "      - uses: actions/checkout@v4\n"
        "      - name: Run CodeTrials sensor\n"
        "        run: |\n"
        "          uv run codetrials sensor init\n"
        "          uv run codetrials sensor normalize\n"
        "          uv run codetrials sensor store --events "
        ".codetrials/sensor/latest/agent-traces.jsonl\n"
        "          uv run codetrials sensor export --format otlp-json\n"
        "          uv run codetrials sensor proof latest\n"
        "          uv run codetrials sensor report --out sensor-report.html\n"
    )
