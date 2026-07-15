# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false
"""Batch 16: Assessment demo fixtures and demo pack."""

from __future__ import annotations

from pathlib import Path

from codetrials.pilot_appliance.demo_fixture import (
    DEMO_SCENARIOS,
    build_demo_fixture,
    write_demo_pack,
)
from codetrials.pilot_appliance.privacy import check_public_artifact_tree


def test_all_demo_scenarios_build() -> None:
    for scenario in DEMO_SCENARIOS:
        fixture = build_demo_fixture(scenario)
        assert fixture["scenario"] == scenario
        assert fixture["bundle"]
        assert fixture["proof_valid"] is True


def test_demo_fixture_deterministic() -> None:
    a = build_demo_fixture("assessment-default")
    b = build_demo_fixture("assessment-default")
    assert a["proof"]["artifact_hash"] == b["proof"]["artifact_hash"]
    assert a["findings"]["findings_hash"] == b["findings"]["findings_hash"]


def test_demo_pack_written_and_source_free(tmp_path: Path) -> None:
    out = tmp_path / "assessment-demo"
    write_demo_pack(out, scenario="assessment-critical")
    for name in ("README.md", "assessment-scope.yaml", "connection-plan.json",
                 "connection-doctor.json", "assessment-run.json", "assessment-findings.json",
                 "finding-review-state.json", "remediation-roadmap.md",
                 "assessment-evidence-bundle.json", "assessment-proof.json",
                 "assessment-report.html", "assessment-report.md", "executive-summary.html",
                 "executive-summary.md", "pilot-success-summary.html",
                 "continuous-monitoring-proposal.md", "demo-script-3min.md",
                 "demo-script-10min.md", "screenshot-checklist.md"):
        assert (out / name).is_file(), name
    assert (out / "security-review-package" / "README.md").is_file()
    check = check_public_artifact_tree(out)
    assert check.status == "passed", [v.to_public_dict() for v in check.violations]


def test_demo_pack_no_fake_claims(tmp_path: Path) -> None:
    out = tmp_path / "demo"
    write_demo_pack(out)
    readme = (out / "README.md").read_text(encoding="utf-8").lower()
    for banned in ("trusted by", "fortune 500", "roi of", "soc 2 certified", "in production at"):
        assert banned not in readme, banned
    assert "local_demo" in readme
