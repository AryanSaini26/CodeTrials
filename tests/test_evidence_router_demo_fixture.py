# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false
"""Batch 15: Evidence Router demo fixtures and demo pack."""

from __future__ import annotations

from pathlib import Path

from codetrials.evidence_router.demo_fixture import (
    DEMO_SCENARIOS,
    build_demo_fixture,
    write_demo_pack,
)
from codetrials.evidence_router.privacy import check_public_artifact_tree


def test_all_demo_scenarios_produce_valid_proof() -> None:
    for scenario in DEMO_SCENARIOS:
        fixture = build_demo_fixture(scenario)
        assert fixture["scenario"] == scenario
        assert fixture["bundle"]
        # The export proof attests what would be routed, not the finding's own proof status,
        # so it verifies for every scenario.
        assert fixture["proof_valid"] is True


def test_demo_fixture_is_deterministic() -> None:
    a = build_demo_fixture("evidence-router-default")
    b = build_demo_fixture("evidence-router-default")
    assert a["finding"]["finding_hash"] == b["finding"]["finding_hash"]
    assert a["export_proof"]["artifact_hash"] == b["export_proof"]["artifact_hash"]


def test_demo_pack_written_and_source_free(tmp_path: Path) -> None:
    out = tmp_path / "evidence-router-demo"
    write_demo_pack(out, scenario="evidence-router-default")
    for name in ("README.md", "finding.json", "normalized-finding.json",
                 "routing-evidence.json",
                 "routing-decision.json", "ocsf-event.json", "ecs-event.json",
                 "slack-alert-preview.json", "jira-ticket-preview.json",
                 "linear-ticket-preview.json",
                 "github-issue-preview.json", "github-check-preview.json",
                 "pagerduty-event-preview.json", "splunk-hec-preview.json",
                 "elastic-event-preview.json", "datadog-event-preview.json", "webhook-preview.json",
                 "export-proof.json", "evidence-router-bundle.json", "evidence-router-report.html",
                 "evidence-router-report.md", "integration-health.json", "demo-script-3min.md",
                 "demo-script-10min.md", "screenshot-checklist.md"):
        assert (out / name).is_file(), name
    check = check_public_artifact_tree(out)
    assert check.status == "passed", [v.to_public_dict() for v in check.violations]


def test_demo_pack_has_no_fake_claims(tmp_path: Path) -> None:
    out = tmp_path / "demo"
    write_demo_pack(out)
    readme = (out / "README.md").read_text(encoding="utf-8").lower()
    for banned in ("trusted by", "fortune 500", "soc 2 certified", "in production at",
                   "guaranteed compliance"):
        assert banned not in readme, banned
    assert "local_demo" in readme
