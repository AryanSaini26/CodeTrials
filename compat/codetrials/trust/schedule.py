"""Continuous evidence schedule (Phase 25).

Generates schedule *configuration* only — the Trust Center does not run background jobs. External CI
drives execution.
"""

from __future__ import annotations

from typing import cast

from codetrials.trust.common import make_id

SCHEMA_VERSION = "1.0"
CADENCES: tuple[str, ...] = ("daily", "weekly", "monthly")

_CRON: dict[str, str] = {
    "daily": "0 6 * * *",
    "weekly": "0 6 * * 1",
    "monthly": "0 6 1 * *",
}


def build_schedule(cadence: str) -> dict[str, object]:
    if cadence not in CADENCES:
        raise ValueError(f"unsupported cadence: {cadence}")
    schedule: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "kind": "trust_schedule",
        "cadence": cadence,
        "cron": _CRON[cadence],
        "execution": "external_ci_only",
        "note": "Trust Center generates config only; run via external CI. No background execution.",
    }
    schedule["schedule_id"] = make_id("cttrustsched", {"cadence": cadence})
    return schedule


def validate_schedule(schedule: object) -> tuple[bool, list[str]]:
    errors: list[str] = []
    if not isinstance(schedule, dict):
        return False, ["schedule is not an object"]
    data = cast("dict[str, object]", schedule)
    if data.get("kind") != "trust_schedule":
        errors.append("kind must be trust_schedule")
    if data.get("cadence") not in CADENCES:
        errors.append(f"unsupported cadence: {data.get('cadence')}")
    return (not errors), errors


def is_valid_schedule(schedule: object) -> bool:
    return validate_schedule(schedule)[0]


def next_run_plan(schedule: dict[str, object]) -> dict[str, object]:
    return {
        "schema_version": SCHEMA_VERSION,
        "kind": "trust_next_run_plan",
        "cadence": schedule.get("cadence"),
        "cron": schedule.get("cron"),
        "steps": [
            "trust evidence index", "trust evidence freshness", "trust inventory build",
            "trust controls evaluate", "trust frameworks map", "trust score",
            "trust gaps analyze", "trust proof latest",
        ],
        "execution": "external_ci_only",
    }


def github_actions_workflow(schedule: dict[str, object]) -> str:
    cron = str(schedule.get("cron", "0 6 * * 1"))
    return (
        "# CodeTrials Trust Center continuous evidence (public-safe; external CI).\n"
        "name: codetrials-trust\n"
        "on:\n"
        "  schedule:\n"
        f"    - cron: \"{cron}\"\n"
        "  workflow_dispatch: {}\n"
        "jobs:\n"
        "  trust:\n"
        "    runs-on: ubuntu-latest\n"
        "    steps:\n"
        "      - uses: actions/checkout@v4\n"
        "      - name: Refresh CodeTrials trust evidence\n"
        "        run: |\n"
        "          uv sync --all-groups\n"
        "          uv run codetrials trust evidence index\n"
        "          uv run codetrials trust inventory build\n"
        "          uv run codetrials trust controls evaluate\n"
        "          uv run codetrials trust score\n"
        "          uv run codetrials trust proof latest\n")
