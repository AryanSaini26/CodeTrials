"""Assurance schedule templates (Trial 031).

Source-free schedule templates (daily/weekly/monthly/quarterly) plus GitHub Actions and generic cron
examples. CodeTrials does not run a hidden background daemon — the schedule is an operator-owned
template, and no secrets are embedded (env-variable names only).
"""

from __future__ import annotations

from typing import cast

import yaml

from codetrials.contracts.reasons import FREQUENCIES

SCHEMA_VERSION = "1.0"

_CRON: dict[str, str] = {
    "daily": "0 6 * * *",
    "weekly": "0 6 * * 1",
    "monthly": "0 6 1 * *",
    "quarterly": "0 6 1 1,4,7,10 *",
}


def default_template(frequency: str = "weekly") -> dict[str, object]:
    frequency = frequency if frequency in FREQUENCIES else "weekly"
    return {
        "schema_version": SCHEMA_VERSION,
        "label": "local_demo",
        "frequency": frequency,
        "cron": _CRON[frequency],
        "runs_background_daemon": False,
        "reason_codes": ["CONTRACT_RUN_READY"],
        "limitations": [
            "schedule_is_an_operator_owned_template_not_a_hidden_daemon",
            "no_secrets_embedded_env_variable_names_only",
        ],
    }


def validate_schedule(schedule: object) -> dict[str, object]:
    errors: list[str] = []
    if not isinstance(schedule, dict):
        return {"valid": False, "errors": ["schedule is not a mapping"]}
    data = cast("dict[str, object]", schedule)
    if str(data.get("frequency")) not in FREQUENCIES:
        errors.append("invalid frequency")
    if data.get("runs_background_daemon") is True:
        errors.append("runs_background_daemon must be false (no hidden daemon)")
    return {"valid": not errors, "errors": errors}


def github_actions_template(frequency: str = "weekly") -> str:
    frequency = frequency if frequency in FREQUENCIES else "weekly"
    return (
        "# CodeTrials Continuous Assurance — scheduled evaluation (source-free)\n"
        "# No secrets embedded; provide any tokens via repository/org secrets by env name.\n"
        "name: codetrials-assurance\n"
        "on:\n"
        "  schedule:\n"
        f"    - cron: \"{_CRON[frequency]}\"\n"
        "  workflow_dispatch: {}\n"
        "jobs:\n"
        "  assurance:\n"
        "    runs-on: ubuntu-latest\n"
        "    steps:\n"
        "      - uses: actions/checkout@v4\n"
        "      - name: Run assurance evaluation\n"
        "        run: |\n"
        "          uv run codetrials contract run latest\n"
        "          uv run codetrials contract proof latest --out contract-proof.json\n"
        "          uv run codetrials contract proof verify contract-proof.json\n"
    )


def render_yaml(template: object) -> str:
    data = cast("dict[str, object]", template) if isinstance(template, dict) else {}
    return yaml.safe_dump(data, sort_keys=False)
