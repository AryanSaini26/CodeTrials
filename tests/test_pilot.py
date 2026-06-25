from __future__ import annotations

from pathlib import Path

import pytest

from codetrials.pilot import (
    build_pilot_report,
    get_pricing_preset,
    invoice_draft_markdown,
    pricing_preset_names,
    proposal_markdown,
    render_pilot_html,
    renewal_plan_markdown,
)
from codetrials.pilot.report import render_pilot_markdown
from codetrials.pilot.workspace import PilotWorkspace, list_pilots


def test_create_builds_workspace(tmp_path: Path) -> None:
    workspace = PilotWorkspace(tmp_path, "Acme Corp")
    record = workspace.create("Acme Corp")
    assert record.pilot_id == "acme-corp"
    assert record.state == "created"
    assert (workspace.root / "intake.yaml").exists()
    assert (workspace.root / "success-criteria.yaml").exists()
    assert (workspace.root / "agents.yaml").exists()
    assert (workspace.root / "suites").is_dir()
    assert "Acme Corp" in (workspace.root / "intake.yaml").read_text(encoding="utf-8")


def test_lifecycle_transitions(tmp_path: Path) -> None:
    workspace = PilotWorkspace(tmp_path, "acme")
    workspace.create()
    workspace.set_state("intake_started")
    workspace.set_pricing("team-beta-299-month")
    record = workspace.set_state("configured")
    assert record.state == "configured"
    assert record.pricing_preset == "team-beta-299-month"
    closed = workspace.set_state("converted")
    assert closed.state == "converted"


def test_create_twice_raises(tmp_path: Path) -> None:
    workspace = PilotWorkspace(tmp_path, "acme")
    workspace.create()
    with pytest.raises(ValueError):
        workspace.create()


def test_unknown_state_raises(tmp_path: Path) -> None:
    workspace = PilotWorkspace(tmp_path, "acme")
    workspace.create()
    with pytest.raises(ValueError):
        workspace.set_state("nope")  # type: ignore[arg-type]


def test_list_pilots(tmp_path: Path) -> None:
    PilotWorkspace(tmp_path, "acme").create()
    PilotWorkspace(tmp_path, "globex").create()
    records = list_pilots(tmp_path)
    assert {r.pilot_id for r in records} == {"acme", "globex"}


def test_pricing_presets() -> None:
    assert "free-design-partner" in pricing_preset_names()
    assert get_pricing_preset("team-beta-299-month").amount_usd == 299
    with pytest.raises(ValueError):
        get_pricing_preset("nope")


def test_documents_generate(tmp_path: Path) -> None:
    workspace = PilotWorkspace(tmp_path, "acme")
    record = workspace.create("Acme")
    preset = get_pricing_preset("paid-private-report-1000")
    assert "Acme" in proposal_markdown(record, preset)
    assert "1,000" in invoice_draft_markdown(record, preset)
    assert "Renewal plan" in renewal_plan_markdown(record, preset)


def test_report_renders_without_metrics(tmp_path: Path) -> None:
    record = PilotWorkspace(tmp_path, "acme").create("Acme")
    report = build_pilot_report(record, None)
    assert "Acme" in render_pilot_html(report)
    assert "Acme" in render_pilot_markdown(report)
    assert report.recommendations
