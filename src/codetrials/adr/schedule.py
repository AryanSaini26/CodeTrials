"""Continuous ADR schedule (Phase 31).

Generates schedule *configuration* only — ADR does not run background jobs. External CI (e.g. GitHub
Actions) drives execution. The highest supported internal conceptual cadence is hourly.
"""

from __future__ import annotations

from typing import cast

from codetrials.adr.common import make_id

SCHEMA_VERSION = "1.0"
CADENCES: tuple[str, ...] = ("hourly", "daily", "weekly")

_CRON: dict[str, str] = {
    "hourly": "0 * * * *",
    "daily": "0 6 * * *",
    "weekly": "0 6 * * 1",
}


def build_schedule(pack_ref: str, cadence: str) -> dict[str, object]:
    if cadence not in CADENCES:
        raise ValueError(f"unsupported cadence: {cadence}")
    schedule: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "kind": "adr_schedule",
        "pack_ref": pack_ref,
        "cadence": cadence,
        "cron": _CRON[cadence],
        "execution": "external_ci_only",
        "note": "ADR generates config only; run via external CI. No background execution.",
    }
    schedule["schedule_id"] = make_id("ctadrsched", {"pack": pack_ref, "cadence": cadence})
    return schedule


def validate_schedule(schedule: object) -> tuple[bool, list[str]]:
    errors: list[str] = []
    if not isinstance(schedule, dict):
        return False, ["schedule is not an object"]
    data = cast("dict[str, object]", schedule)
    if data.get("kind") != "adr_schedule":
        errors.append("kind must be adr_schedule")
    if data.get("cadence") not in CADENCES:
        errors.append(f"unsupported cadence: {data.get('cadence')}")
    return (not errors), errors


def is_valid_schedule(schedule: object) -> bool:
    return validate_schedule(schedule)[0]


def next_run_plan(schedule: dict[str, object]) -> dict[str, object]:
    return {
        "schema_version": SCHEMA_VERSION,
        "kind": "adr_next_run_plan",
        "cadence": schedule.get("cadence"),
        "cron": schedule.get("cron"),
        "steps": [
            "adr ingest all", "adr sessions build", "adr detect", "adr correlate",
            "adr incidents build", "adr score", "adr evidence latest", "adr proof latest",
            "adr export alert latest",
        ],
        "execution": "external_ci_only",
    }


def github_actions_workflow(schedule: dict[str, object]) -> str:
    cron = str(schedule.get("cron", "0 6 * * *"))
    return (
        "# CodeTrials ADR continuous monitoring (public-safe; external CI).\n"
        "name: codetrials-adr\n"
        "on:\n"
        "  schedule:\n"
        f"    - cron: \"{cron}\"\n"
        "  workflow_dispatch: {}\n"
        "jobs:\n"
        "  adr:\n"
        "    runs-on: ubuntu-latest\n"
        "    steps:\n"
        "      - uses: actions/checkout@v4\n"
        "      - name: Run CodeTrials ADR\n"
        "        run: |\n"
        "          uv sync --all-groups\n"
        "          uv run codetrials adr ingest all\n"
        "          uv run codetrials adr sessions build\n"
        "          uv run codetrials adr detect\n"
        "          uv run codetrials adr correlate\n"
        "          uv run codetrials adr incidents build\n"
        "          uv run codetrials adr score\n"
        "          uv run codetrials adr proof latest\n")
