# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 8: weekly/monthly digests + schedule templates."""

from __future__ import annotations

from pathlib import Path

from codetrials.control_tower.common import find_forbidden_keys
from codetrials.control_tower.digests import (
    build_digest,
    explain_digest,
    render_html,
    render_markdown,
)
from codetrials.control_tower.schedule import (
    default_template,
    github_actions_template,
    run_once,
    validate_schedule,
)


def _artifacts() -> dict[str, object]:
    return {
        "snapshot": {"snapshot_hash": "h", "exposure_bucket": "high"},
        "drift": {"worst_drift_severity_bucket": "critical", "drift_count": 2, "findings": [
            {"drift_category": "new_untrusted_mcp_tool", "drift_severity_bucket": "high"},
            {"drift_category": "new_proof_failure", "drift_severity_bucket": "critical"}]},
        "controls": {"controls": [
            {"control_category": "proof_before_merge", "control_status_bucket": "failing"}]},
        "slo": {"slos": [
            {"slo_category": "no_critical_unblocked_exposure_paths",
             "slo_status_bucket": "breached"}]},
        "trends": {"risk_direction": "risk_worsened"},
        "mobilization": {"actions": [
            {"mobilization_category": "require_proof_before_merge"}]},
        "proof": {"proof_status": "control_tower_proof_valid"},
    }


def test_weekly_digest_source_free() -> None:
    digest = build_digest(_artifacts(), period="weekly")
    assert digest["digest_period_bucket"] == "weekly"
    assert digest["what_changed"] == "risk_worsened"
    assert "new_untrusted_mcp_tool" in digest["top_new_risk_categories"]
    assert digest["mcp_tool_drift"] is True
    assert digest["change_assurance_drift"] is False
    assert find_forbidden_keys(digest) == []


def test_digest_markdown_and_html() -> None:
    digest = build_digest(_artifacts(), period="weekly")
    md = render_markdown(digest)
    assert md.startswith("# Weekly Agentic Risk Digest")
    assert "Control failures" in md
    html_text = render_html(digest)
    assert "<!doctype html>" in html_text
    monthly = render_html(build_digest(_artifacts(), period="monthly"))
    assert "Monthly Agentic Control Report" in monthly


def test_digest_no_fake_claims() -> None:
    # The digest's own executive summary and categories carry no fabricated claims.
    digest = build_digest(_artifacts())
    summary = str(digest["executive_summary"]).lower()
    for banned in ("fortune 500", "trusted by", "revenue", "customers", "soc 2", "in production"):
        assert banned not in summary
    assert "no production, revenue, or customer claims" in explain_digest(digest).lower()


def test_schedule_templates_valid() -> None:
    for freq in ("daily", "weekly", "monthly"):
        ok, errors = validate_schedule(default_template(freq))
        assert ok, errors
    gha = github_actions_template("daily")
    assert "cron:" in gha
    assert "control-tower run once" in gha
    assert "${{ secrets" not in gha  # no secret references in the workflow


def test_schedule_rejects_unsafe() -> None:
    ok, errors = validate_schedule(default_template().replace(
        "allow_background_daemon: false", "allow_background_daemon: true"))
    assert ok is False
    assert any("daemon" in e for e in errors)


def test_run_once_no_daemon(tmp_path: Path) -> None:
    # Seed one source so the snapshot has evidence.
    latest = tmp_path / ".codetrials" / "exposure" / "latest"
    latest.mkdir(parents=True, exist_ok=True)
    (latest / "exposure-scorecard.json").write_text('{"overall_exposure_bucket": "high"}',
                                                    encoding="utf-8")
    result = run_once(tmp_path)
    assert result["ran"] == ["snapshot", "drift", "controls", "slo", "triage"]
    ct_latest = tmp_path / ".codetrials" / "control-tower" / "latest"
    assert (ct_latest / "posture-snapshot.json").is_file()
    assert (ct_latest / "triage-plan.json").is_file()
