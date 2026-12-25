"""v4.4.1 private target-list schema and founder pipeline hygiene.

Public artifacts define schemas, stages, counts, and weekly reporting categories.  Real names,
emails, target research, call notes, and contract state belong only under
``.codetrials/commercial/private/`` and are summarized here as source-free counts.
"""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Mapping
from pathlib import Path
from typing import cast

from codetrials.commercial.privacy import assert_commercial_public_asset

PRIVATE_COMMERCIAL_ROOT = ".codetrials/commercial/private/"

TARGET_LIST_FIELDS: tuple[str, ...] = (
    "anonymous_account_id",
    "real_name_private_only",
    "segment",
    "employee_size_bucket",
    "enterprise_sales_evidence",
    "github_mcp_ci_or_a2a_relevance",
    "regulated_customer_evidence",
    "security_review_evidence",
    "likely_pain",
    "likely_buyer",
    "warm_introduction_path",
    "public_source_references",
    "qualification_status",
    "pipeline_stage",
    "last_action",
    "next_action",
)

PIPELINE_STAGES: tuple[str, ...] = (
    "researched",
    "introduction_requested",
    "contacted",
    "responded",
    "discovery_scheduled",
    "discovery_completed",
    "qualified",
    "technical_followup",
    "pilot_candidate",
    "proposal_sent",
    "security_review",
    "verbal_commit",
    "contract_sent",
    "paid",
    "pilot_active",
    "converted",
    "closed_lost",
    "nurture",
)

WEEKLY_REPORT_FIELDS: tuple[str, ...] = (
    "new_accounts",
    "outreach_sent",
    "replies",
    "discovery_calls",
    "qualified_problems",
    "technical_followups",
    "proposals",
    "paid_pilots",
    "lost_reasons",
    "next_actions",
    "stalled_opportunities",
)


def target_list_schema() -> dict[str, object]:
    """Return the private target-list schema (source-free description only)."""

    schema: dict[str, object] = {
        "schema_version": "4.4.1",
        "private_storage": PRIVATE_COMMERCIAL_ROOT,
        "fields": list(TARGET_LIST_FIELDS),
        "required_fields": list(TARGET_LIST_FIELDS),
        "segments": [
            "agent_vendor",
            "enterprise_security",
            "platform_security",
            "developer_productivity",
            "ai_governance",
            "channel_partner",
        ],
        "privacy": [
            "real names and contact details stay in private data only",
            "public summaries use anonymous account IDs, buckets, categories, and counts",
            "do not imply employer sponsorship or customer relationship without authorization",
        ],
        "label": "local_demo",
    }
    assert_commercial_public_asset(schema, source="target-list-schema.json")
    return schema


def target_list_csv_template(rows: int = 10) -> str:
    """Return an empty CSV template for private target-list entry."""

    safe_rows = max(1, min(rows, 200))
    lines = [",".join(TARGET_LIST_FIELDS)]
    blank = ",".join("" for _ in TARGET_LIST_FIELDS)
    lines.extend(blank for _ in range(safe_rows))
    text = "\n".join(lines) + "\n"
    assert_commercial_public_asset(
        {"fields": list(TARGET_LIST_FIELDS), "row_count": safe_rows, "label": "local_demo"},
        source="target-list-template.json",
    )
    return text


def pipeline_template() -> dict[str, object]:
    """Return the private founder pipeline template."""

    template: dict[str, object] = {
        "schema_version": "4.4.1",
        "private_storage": PRIVATE_COMMERCIAL_ROOT,
        "stages": list(PIPELINE_STAGES),
        "accounts": [],
        "notes": [
            "records ship empty; do not fabricate pipeline entries",
            "real names, emails, notes, and contract status stay in private data",
        ],
        "label": "local_demo",
    }
    assert_commercial_public_asset(template, source="founder-pipeline-template.json")
    return template


def summarize_pipeline(payload: Mapping[str, object]) -> dict[str, object]:
    """Summarize a private pipeline payload into source-free counts."""

    accounts = payload.get("accounts")
    rows = cast("list[object]", accounts) if isinstance(accounts, list) else []
    by_stage: Counter[str] = Counter()
    by_segment: Counter[str] = Counter()
    next_actions: Counter[str] = Counter()
    stalled = 0
    for row in rows:
        if not isinstance(row, dict):
            continue
        data = cast("dict[str, object]", row)
        stage = str(data.get("pipeline_stage", "unknown"))
        segment = str(data.get("segment", "unknown"))
        next_action = str(data.get("next_action", "unknown"))
        if stage not in PIPELINE_STAGES:
            stage = "unknown"
        by_stage[stage] += 1
        by_segment[segment] += 1
        next_actions[next_action] += 1
        if str(data.get("stalled", "false")).lower() == "true":
            stalled += 1
    summary: dict[str, object] = {
        "schema_version": "4.4.1",
        "total_accounts": len(rows),
        "stage_counts": dict(sorted(by_stage.items())),
        "segment_counts": dict(sorted(by_segment.items())),
        "next_action_counts": dict(sorted(next_actions.items())),
        "stalled_opportunities": stalled,
        "private_storage": PRIVATE_COMMERCIAL_ROOT,
        "label": "local_demo",
    }
    assert_commercial_public_asset(summary, source="pipeline-summary.json")
    return summary


def weekly_report_template() -> dict[str, object]:
    """Return a weekly source-free founder pipeline report template."""

    report: dict[str, object] = {
        "schema_version": "4.4.1",
        "week_start": "",
        "metrics": {field: 0 for field in WEEKLY_REPORT_FIELDS},
        "lost_reason_counts": {},
        "next_action_counts": {},
        "stage_counts": {},
        "human_notes_private_only": True,
        "private_storage": PRIVATE_COMMERCIAL_ROOT,
        "label": "local_demo",
    }
    assert_commercial_public_asset(report, source="weekly-report-template.json")
    return report


def pipeline_hygiene_report(payload: Mapping[str, object]) -> dict[str, object]:
    """Return source-free hygiene checks for the private founder pipeline."""

    summary = summarize_pipeline(payload)
    total = _int(summary["total_accounts"])
    stage_counts = cast("dict[str, object]", summary["stage_counts"])
    issues: list[str] = []
    if total == 0:
        issues.append("PIPELINE_EMPTY")
    if sum(_int(value) for value in stage_counts.values()) != total:
        issues.append("PIPELINE_STAGE_COUNT_MISMATCH")
    if _int(summary["stalled_opportunities"]) > 0:
        issues.append("PIPELINE_HAS_STALLED_OPPORTUNITIES")
    report: dict[str, object] = {
        "schema_version": "4.4.1",
        "summary": summary,
        "issues": issues,
        "hygiene_status": "needs_attention" if issues else "ok",
        "label": "local_demo",
    }
    assert_commercial_public_asset(report, source="pipeline-hygiene.json")
    return report


def phase5_summary() -> dict[str, object]:
    """Return a source-free Phase 5 implementation summary."""

    summary: dict[str, object] = {
        "schema_version": "4.4.1",
        "phase": "private_target_list_and_founder_pipeline",
        "code_tickets": ["025", "028", "029"],
        "human_tickets": ["026", "027"],
        "target_list_fields": list(TARGET_LIST_FIELDS),
        "pipeline_stages": list(PIPELINE_STAGES),
        "weekly_report_fields": list(WEEKLY_REPORT_FIELDS),
        "private_storage": PRIVATE_COMMERCIAL_ROOT,
        "human_work_not_completed": [
            "first target list",
            "warm-introduction map",
        ],
        "label": "local_demo",
    }
    assert_commercial_public_asset(summary, source="phase5-summary.json")
    return summary


def write_founder_pipeline_pack(out_dir: Path) -> Path:
    """Write private-pipeline schemas and templates."""

    out_dir.mkdir(parents=True, exist_ok=True)
    _write_json(out_dir / "target-list-schema.json", target_list_schema())
    _write_text(out_dir / "target-list-template.csv", target_list_csv_template(rows=50))
    _write_json(out_dir / "pipeline-template.json", pipeline_template())
    _write_json(out_dir / "weekly-report-template.json", weekly_report_template())
    _write_json(out_dir / "phase5-summary.json", phase5_summary())
    return out_dir


def load_pipeline_payload(path: Path) -> dict[str, object]:
    """Load a source-free private-pipeline JSON projection."""

    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"invalid pipeline JSON: {error}") from error
    if not isinstance(raw, dict):
        raise ValueError("pipeline JSON must be an object")
    return cast("dict[str, object]", raw)


def _int(value: object) -> int:
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.isdigit():
        return int(value)
    return 0


def _write_json(path: Path, payload: object) -> None:
    assert_commercial_public_asset(payload, source=path.name)
    _write_text(path, json.dumps(payload, indent=2, sort_keys=True) + "\n")


def _write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)
