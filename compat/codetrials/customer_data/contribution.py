"""Build and guard anonymized aggregate contributions.

A contribution contains **only** aggregate metrics and finding categories. Source
code, diffs, logs, hidden outputs, Slack content, prompts, repo names, company
names, and file paths are never included. Two independent guards (telemetry and
cloud) are run over the payload and raise if anything forbidden slips in.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

from codetrials.analytics import compute_org_metrics
from codetrials.db import RunRepository

CONTRIB_LEVELS = ("aggregate",)


class ContributionError(RuntimeError):
    pass


def _opt_in_path(repo_root: Path) -> Path:
    return repo_root / ".codetrials" / "customer-data.json"


def is_opted_in(repo_root: Path) -> bool:
    path = _opt_in_path(repo_root)
    if not path.is_file():
        return False
    try:
        raw: object = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return False
    return isinstance(raw, dict) and cast("dict[str, object]", raw).get("opt_in") is True


def set_opt_in(repo_root: Path, value: bool) -> None:
    path = _opt_in_path(repo_root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"opt_in": value}, indent=2) + "\n", encoding="utf-8")


def contribution_opt_in(repo_root: Path) -> bool:
    return is_opted_in(repo_root)


def _finding_category_counts(history: RunRepository, *, limit: int = 500) -> dict[str, int]:
    counts: dict[str, int] = {}
    for suite in history.list_suite_runs(limit):
        for run in history.list_agent_runs(suite.id):
            for finding in history.list_findings(run.id):
                counts[finding.category] = counts.get(finding.category, 0) + 1
    return counts


def build_contribution(history: RunRepository, level: str = "aggregate") -> dict[str, object]:
    """Build an anonymized aggregate contribution payload and prove it is safe."""
    if level not in CONTRIB_LEVELS:
        raise ContributionError(
            f"unknown level {level!r}; choose one of: {', '.join(CONTRIB_LEVELS)}"
        )
    metrics = compute_org_metrics(history)
    payload: dict[str, object] = {
        "level": level,
        "schema": "customer-data/aggregate/v1",
        "metrics": {
            "evaluations": metrics.evaluations,
            "trusted": metrics.trusted,
            "blocked": metrics.blocked,
            "failed": metrics.failed,
            "policy_block_rate": round(metrics.policy_block_rate, 4),
            "hidden_failure_rate": round(metrics.hidden_failure_rate, 4),
            "security_finding_rate": round(metrics.security_finding_rate, 4),
        },
        "by_agent": [
            {
                "agent_name": a.agent_name,
                "evaluations": a.evaluations,
                "trusted": a.trusted,
                "blocked": a.blocked,
            }
            for a in metrics.by_agent
        ],
        "finding_categories": _finding_category_counts(history),
    }
    _assert_contribution_safe(payload)
    return payload


def _assert_contribution_safe(payload: dict[str, object]) -> None:
    from codetrials.cloud.redaction import CloudRedactionError, assert_upload_safe
    from codetrials.telemetry.redaction import TelemetryError, assert_no_forbidden

    try:
        assert_no_forbidden(payload)
        assert_upload_safe(payload)
    except (TelemetryError, CloudRedactionError) as error:
        raise ContributionError(f"contribution payload is not safe: {error}") from error
