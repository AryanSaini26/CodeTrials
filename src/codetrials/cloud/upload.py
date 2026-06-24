"""Build a redacted upload payload from a local suite run.

Uploads carry only *summaries* — scores, trust, finding metadata, policy
decisions, and artifact hashes. Never source, diffs, logs, or secrets.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Literal

from codetrials import __version__
from codetrials.benchmark import build_benchmark_report, report_to_dict
from codetrials.cloud.redaction import assert_upload_safe
from codetrials.db import RunRepository

Visibility = Literal["public", "private"]


@dataclass(frozen=True, slots=True)
class UploadPayload:
    suite_run_id: str
    title: str
    visibility: Visibility
    body: dict[str, object]


def build_upload_payload(
    history: RunRepository,
    suite_run_id: str,
    *,
    visibility: Visibility = "private",
    title: str | None = None,
) -> UploadPayload:
    """Assemble and validate a redacted upload payload for a suite run."""
    suite = history.get_suite_run(suite_run_id)
    if suite is None:
        raise ValueError(f"unknown suite run: {suite_run_id}")
    report = build_benchmark_report(history, suite_run_id)
    findings_metadata = _findings_metadata(history, suite_run_id)
    body: dict[str, object] = {
        "codetrials_version": __version__,
        "suite_run_id": suite.id,
        "visibility": visibility,
        "created_at": datetime.now(UTC).isoformat(),
        "summary": report_to_dict(report),
        "findings_metadata": findings_metadata,
    }
    # Final guard: refuse to upload anything carrying code/diffs/logs/secrets.
    assert_upload_safe(body)
    return UploadPayload(
        suite_run_id=suite.id,
        title=title or f"{suite.suite_name} report",
        visibility=visibility,
        body=body,
    )


def _findings_metadata(history: RunRepository, suite_run_id: str) -> dict[str, object]:
    by_category: dict[str, int] = {}
    by_severity: dict[str, int] = {}
    total = 0
    for run in history.list_agent_runs(suite_run_id):
        for finding in history.list_findings(run.id):
            # Only categories/severities/blocking — never messages or paths.
            by_category[finding.category] = by_category.get(finding.category, 0) + 1
            by_severity[finding.severity] = by_severity.get(finding.severity, 0) + 1
            total += 1
    return {"total": total, "by_category": by_category, "by_severity": by_severity}
