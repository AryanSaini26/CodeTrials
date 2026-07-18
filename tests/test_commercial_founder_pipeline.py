# pyright: reportUnknownMemberType=false
"""v4.4.1 Phase 5: private target-list schema and founder pipeline."""

from __future__ import annotations

from pathlib import Path
from typing import cast

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.commercial.founder_pipeline import (
    PIPELINE_STAGES,
    TARGET_LIST_FIELDS,
    WEEKLY_REPORT_FIELDS,
    phase5_summary,
    pipeline_hygiene_report,
    pipeline_template,
    summarize_pipeline,
    target_list_csv_template,
    target_list_schema,
    weekly_report_template,
    write_founder_pipeline_pack,
)
from tests.git_helpers import create_repository

runner = CliRunner()


def test_target_list_schema_and_csv_template_are_private_and_complete() -> None:
    schema = target_list_schema()
    assert schema["private_storage"] == ".codetrials/commercial/private/"
    assert schema["fields"] == list(TARGET_LIST_FIELDS)
    assert "real_name_private_only" in cast("list[object]", schema["fields"])

    csv_text = target_list_csv_template(rows=3)
    assert csv_text.splitlines()[0].split(",") == list(TARGET_LIST_FIELDS)
    assert len(csv_text.splitlines()) == 4


def test_pipeline_template_has_required_v441_stages() -> None:
    template = pipeline_template()
    assert template["stages"] == list(PIPELINE_STAGES)
    stages = cast("list[object]", template["stages"])
    for stage in ("researched", "proposal_sent", "paid", "pilot_active", "converted"):
        assert stage in stages
    assert template["accounts"] == []


def test_pipeline_summary_and_hygiene_are_source_free_counts() -> None:
    payload = {
        "accounts": [
            {
                "anonymous_account_id": "acct-001",
                "segment": "agent_vendor",
                "pipeline_stage": "contacted",
                "next_action": "follow_up",
            },
            {
                "anonymous_account_id": "acct-002",
                "segment": "enterprise_security",
                "pipeline_stage": "proposal_sent",
                "next_action": "security_review",
                "stalled": "true",
            },
        ]
    }
    summary = summarize_pipeline(payload)
    assert summary["total_accounts"] == 2
    assert summary["stage_counts"] == {"contacted": 1, "proposal_sent": 1}
    assert summary["stalled_opportunities"] == 1

    hygiene = pipeline_hygiene_report(payload)
    assert hygiene["hygiene_status"] == "needs_attention"
    assert "PIPELINE_HAS_STALLED_OPPORTUNITIES" in cast("list[object]", hygiene["issues"])

    empty = pipeline_hygiene_report(pipeline_template())
    assert empty["hygiene_status"] == "needs_attention"
    assert "PIPELINE_EMPTY" in cast("list[object]", empty["issues"])


def test_weekly_report_template_and_phase5_summary() -> None:
    weekly = weekly_report_template()
    assert set(cast("dict[str, object]", weekly["metrics"])) == set(WEEKLY_REPORT_FIELDS)
    assert weekly["human_notes_private_only"] is True

    summary = phase5_summary()
    assert summary["code_tickets"] == ["025", "028", "029"]
    assert summary["human_tickets"] == ["026", "027"]
    assert "first target list" in str(summary["human_work_not_completed"])


def test_founder_pipeline_pack_and_cli(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    target = write_founder_pipeline_pack(tmp_path / "pack")
    assert (target / "target-list-schema.json").is_file()
    assert (target / "target-list-template.csv").is_file()
    assert (target / "pipeline-template.json").is_file()
    assert (target / "weekly-report-template.json").is_file()

    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)

    schema = runner.invoke(app, ["commercial", "founder-pipeline", "target-schema"])
    assert schema.exit_code == 0, schema.output
    assert "real_name_private_only" in schema.output

    csv_result = runner.invoke(
        app,
        [
            "commercial",
            "founder-pipeline",
            "target-template",
            "--rows",
            "2",
            "--out",
            "targets.csv",
        ],
    )
    assert csv_result.exit_code == 0, csv_result.output
    assert (root / "targets.csv").is_file()

    template = runner.invoke(
        app,
        ["commercial", "founder-pipeline", "pipeline-template", "--out", "pipeline.json"],
    )
    assert template.exit_code == 0, template.output

    summary = runner.invoke(
        app,
        ["commercial", "founder-pipeline", "summary", "pipeline.json", "--out", "summary.json"],
    )
    assert summary.exit_code == 0, summary.output
    assert (root / "summary.json").is_file()

    hygiene = runner.invoke(app, ["commercial", "founder-pipeline", "hygiene", "pipeline.json"])
    assert hygiene.exit_code == 1
    assert "PIPELINE_EMPTY" in hygiene.output

    weekly = runner.invoke(
        app,
        ["commercial", "founder-pipeline", "weekly-template", "--out", "weekly.json"],
    )
    assert weekly.exit_code == 0, weekly.output
    assert (root / "weekly.json").is_file()

    pack = runner.invoke(app, ["commercial", "founder-pipeline", "pack", "--out", "pack"])
    assert pack.exit_code == 0, pack.output
    assert (root / "pack" / "phase5-summary.json").is_file()
