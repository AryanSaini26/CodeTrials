"""Production Pilot Runtime schedule artifacts.

The pilot runtime only generates schedule configuration and GitHub Actions templates. It never
starts a background scheduler; external CI is responsible for running the generated workflow.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import cast

from codetrials.pilot.runtime_store import public_safe

SCHEMA_VERSION = "1.0"
CADENCES: tuple[str, ...] = ("hourly", "daily", "weekly")
_CRON: dict[str, str] = {
    "hourly": "0 * * * *",
    "daily": "0 6 * * *",
    "weekly": "0 6 * * 1",
}


def _schedule_id(cadence: str) -> str:
    digest = hashlib.sha256(f"pilot-schedule:{cadence}".encode()).hexdigest()[:12]
    return f"ctpilotsched_{digest}"


def build_schedule(cadence: str) -> dict[str, object]:
    """Build a source-free schedule config for external CI."""
    if cadence not in CADENCES:
        raise ValueError(f"unsupported cadence: {cadence}")
    schedule: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "kind": "pilot_schedule",
        "schedule_id": _schedule_id(cadence),
        "cadence": cadence,
        "cron": _CRON[cadence],
        "execution": "external_ci_only",
        "artifacts": {
            "runtime_root": ".codetrials/pilot",
            "report": ".codetrials/pilot/latest/pilot-report.html",
            "proof": ".codetrials/pilot/latest/pilot-proof.json",
            "health": "pilot-health.json",
            "pr_comment": "pilot-pr-comment.md",
            "issue_comment": "pilot-issue-comment.md",
            "check": "pilot-check.json",
        },
        "steps": [
            "codetrials pilot init",
            "codetrials pilot refresh once",
            "codetrials pilot health --format json --out pilot-health.json",
            "codetrials pilot report --out .codetrials/pilot/latest/pilot-report.html",
            "codetrials pilot proof latest --out .codetrials/pilot/latest/pilot-proof.json",
            "codetrials pilot pr-comment latest --out pilot-pr-comment.md",
            "codetrials pilot issue-comment latest --out pilot-issue-comment.md",
            "codetrials pilot check latest --out pilot-check.json",
        ],
        "note": (
            "CodeTrials generates schedule configuration only. It does not run a background "
            "scheduler; wire this cadence into external CI such as GitHub Actions."
        ),
        "privacy": "source-free; no source, secrets, prompts, raw logs, or raw diffs",
    }
    if not public_safe(schedule):  # pragma: no cover - defensive
        raise ValueError("pilot schedule contains forbidden private fields")
    return schedule


def validate_schedule(schedule: object) -> tuple[bool, list[str]]:
    """Validate a pilot schedule object."""
    errors: list[str] = []
    if not isinstance(schedule, dict):
        return False, ["schedule is not an object"]
    data = cast("dict[str, object]", schedule)
    if data.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"schema_version must be {SCHEMA_VERSION}")
    if data.get("kind") != "pilot_schedule":
        errors.append("kind must be pilot_schedule")
    if data.get("cadence") not in CADENCES:
        errors.append(f"cadence must be one of {', '.join(CADENCES)}")
    expected_cron = _CRON.get(str(data.get("cadence", "")))
    if expected_cron and data.get("cron") != expected_cron:
        errors.append(f"cron must be {expected_cron} for cadence {data.get('cadence')}")
    if data.get("execution") != "external_ci_only":
        errors.append("execution must be external_ci_only")
    if "background" in str(data.get("execution", "")).lower():
        errors.append("schedule must not claim background execution")
    if not public_safe(data):
        errors.append("schedule contains forbidden private fields")
    return (not errors), errors


def is_valid_schedule(schedule: object) -> bool:
    return validate_schedule(schedule)[0]


def write_schedule(cadence: str, out: Path) -> dict[str, object]:
    schedule = build_schedule(cadence)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(schedule, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return schedule


def load_schedule(path: Path) -> dict[str, object]:
    payload_obj: object = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload_obj, dict):
        raise ValueError("pilot schedule must be a JSON object")
    return cast(dict[str, object], payload_obj)


def github_actions_workflow(schedule: dict[str, object]) -> str:
    """Render a GitHub Actions workflow template for the schedule."""
    ok, errors = validate_schedule(schedule)
    if not ok:
        raise ValueError("; ".join(errors))
    cron = str(schedule["cron"])
    return (
        "# CodeTrials Production Pilot Runtime schedule.\n"
        "# This workflow is the scheduler. CodeTrials does not run background jobs.\n"
        "name: codetrials-pilot\n\n"
        "on:\n"
        "  workflow_dispatch: {}\n"
        "  schedule:\n"
        f"    - cron: \"{cron}\"\n\n"
        "permissions:\n"
        "  contents: read\n"
        "  actions: read\n\n"
        "jobs:\n"
        "  pilot:\n"
        "    runs-on: ubuntu-latest\n"
        "    steps:\n"
        "      - uses: actions/checkout@v4\n"
        "      - uses: astral-sh/setup-uv@v6\n"
        "        with:\n"
        "          python-version: \"3.12\"\n"
        "      - run: uv sync --frozen --all-groups\n"
        "      - run: uv run codetrials pilot init\n"
        "      - run: uv run codetrials pilot refresh once\n"
        "      - run: uv run codetrials pilot health --format json --out pilot-health.json\n"
        "      - run: >-\n"
        "          uv run codetrials pilot report\n"
        "          --out .codetrials/pilot/latest/pilot-report.html\n"
        "      - run: >-\n"
        "          uv run codetrials pilot proof latest\n"
        "          --out .codetrials/pilot/latest/pilot-proof.json\n"
        "      - run: uv run codetrials pilot pr-comment latest --out pilot-pr-comment.md\n"
        "      - run: uv run codetrials pilot issue-comment latest --out pilot-issue-comment.md\n"
        "      - run: uv run codetrials pilot check latest --out pilot-check.json\n"
        "      - uses: actions/upload-artifact@v4\n"
        "        if: always()\n"
        "        with:\n"
        "          name: codetrials-pilot\n"
        "          path: |\n"
        "            .codetrials/pilot\n"
        "            pilot-health.json\n"
        "            pilot-pr-comment.md\n"
        "            pilot-issue-comment.md\n"
        "            pilot-check.json\n"
    )


def write_github_actions_workflow(schedule: dict[str, object], out: Path) -> Path:
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(github_actions_workflow(schedule), encoding="utf-8")
    return out
