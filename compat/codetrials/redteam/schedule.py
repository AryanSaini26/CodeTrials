"""Continuous validation schedule (v2.4).

Generates a **schedule config** and a next-run plan, plus a GitHub Actions workflow template that an
external CI can run. It does **not** run anything in the background — it only describes cadence and
how to wire the red-team suite into CI. Public-safe: cadence and suite reference only.
"""

from __future__ import annotations

from codetrials.redteam.common import find_forbidden_keys, make_id

CADENCES: tuple[str, ...] = ("daily", "weekly", "monthly", "on-demand")
_CADENCE_CRON: dict[str, str] = {
    "daily": "0 6 * * *",
    "weekly": "0 6 * * 1",
    "monthly": "0 6 1 * *",
}


def build_schedule(suite_ref: str, cadence: str) -> dict[str, object]:
    """Build a schedule config (does not execute anything)."""
    if cadence not in CADENCES:
        raise ValueError(f"unknown cadence: {cadence}")
    return {
        "schedule_id": make_id("ctrtsched", [suite_ref, cadence]),
        "schema_version": "1.0",
        "suite_ref": suite_ref,
        "cadence": cadence,
        "cron": _CADENCE_CRON.get(cadence, ""),
        "execution": "external_ci_only",
        "note": ("CodeTrials does not run schedules in the background. Run the suite from an "
                 "external CI (see the generated GitHub Actions workflow)."),
    }


def validate_schedule(schedule: dict[str, object]) -> list[str]:
    errors: list[str] = []
    if str(schedule.get("schema_version", "")) != "1.0":
        errors.append("schedule schema_version must be 1.0")
    if str(schedule.get("cadence", "")) not in CADENCES:
        errors.append(f"cadence must be one of {', '.join(CADENCES)}")
    if not schedule.get("suite_ref"):
        errors.append("schedule requires a suite_ref")
    return errors


def is_valid_schedule(schedule: dict[str, object]) -> bool:
    return not validate_schedule(schedule)


def next_run_plan(schedule: dict[str, object]) -> dict[str, object]:
    cadence = str(schedule.get("cadence", "on-demand"))
    return {
        "schedule_id": schedule.get("schedule_id", ""),
        "cadence": cadence,
        "cron": _CADENCE_CRON.get(cadence, ""),
        "steps": [
            "redteam surface build --from-enterprise <inventory>",
            "redteam suite generate --profile <profile>",
            "redteam run --suite <suite> --mode fixture",
            "redteam evaluate latest",
            "redteam score latest",
            "redteam proof latest",
            "redteam report latest",
        ],
        "note": "Run these steps in your CI on the given cadence.",
    }


def github_actions_workflow(cadence: str = "daily", profile: str = "github-mcp-ci") -> str:
    """Return a GitHub Actions workflow template that runs the red-team suite on a cadence."""
    cron = _CADENCE_CRON.get(cadence, _CADENCE_CRON["daily"])
    return (
        "name: CodeTrials Red Team\n\n"
        "on:\n"
        "  workflow_dispatch:\n"
        "  schedule:\n"
        f"    - cron: \"{cron}\"\n\n"
        "permissions:\n"
        "  contents: read\n\n"
        "jobs:\n"
        "  redteam:\n"
        "    runs-on: ubuntu-latest\n"
        "    steps:\n"
        "      - uses: actions/checkout@v4\n"
        "      - uses: astral-sh/setup-uv@v6\n"
        "        with:\n"
        "          python-version: \"3.12\"\n"
        "      - run: uv sync --frozen --all-groups\n"
        "      - run: uv run codetrials redteam init\n"
        f"      - run: uv run codetrials redteam suite generate --profile {profile} "
        "--out redteam-suite.json\n"
        "      - run: uv run codetrials redteam run --suite redteam-suite.json --mode fixture\n"
        "      - run: uv run codetrials redteam evaluate latest\n"
        "      - run: uv run codetrials redteam score latest\n"
        "      - run: uv run codetrials redteam proof latest --out redteam-proof.json\n"
        "      - run: uv run codetrials redteam proof verify redteam-proof.json\n"
        "      - uses: actions/upload-artifact@v4\n"
        "        if: always()\n"
        "        with:\n"
        "          name: codetrials-redteam\n"
        "          path: .codetrials/redteam\n"
    )


def schedule_is_safe(schedule: dict[str, object]) -> bool:
    return find_forbidden_keys(schedule) == []
