# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false, reportOperatorIssue=false
"""Batch 8: Assessment remediation roadmap."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.pilot_appliance import findings as findings_mod
from codetrials.pilot_appliance import remediation as remediation_mod
from codetrials.pilot_appliance.privacy import assert_pilot_public_artifact

_REPO = Path(__file__).resolve().parents[1]
_SAMPLE = json.loads(
    (_REPO / "fixtures/pilot_appliance/findings/sample-findings.json").read_text())


def _findings(tmp_path: Path) -> dict[str, object]:
    return findings_mod.collect_findings(tmp_path, extra=list(_SAMPLE))


def test_roadmap_source_free_and_has_windows(tmp_path: Path) -> None:
    roadmap = remediation_mod.build_roadmap(_findings(tmp_path))
    windows = roadmap["windows"]
    assert set(windows) == {"first_7_days", "first_30_days", "first_60_days",
                            "continuous_monitoring"}
    assert roadmap["remediation_roadmap_hash"]
    assert_pilot_public_artifact(roadmap, source="remediation-roadmap.json")


def test_critical_findings_go_to_first_7_days(tmp_path: Path) -> None:
    roadmap = remediation_mod.build_roadmap(_findings(tmp_path))
    first7 = roadmap["windows"]["first_7_days"]
    assert any(item["priority_bucket"] == "critical" for item in first7)


def test_markdown_links_finding_hashes_and_no_fake_roi(tmp_path: Path) -> None:
    roadmap = remediation_mod.build_roadmap(_findings(tmp_path))
    md = remediation_mod.render_markdown(roadmap)
    assert "remediation roadmap" in md.lower()
    assert "First 7 days" in md
    lowered = md.lower()
    for banned in ("roi of", "saved $", "guaranteed roi", "increased revenue", "http://",
                   "https://"):
        assert banned not in lowered, banned
    assert_pilot_public_artifact(md, source="remediation-roadmap.md")


def test_empty_findings_roadmap(tmp_path: Path) -> None:
    roadmap = remediation_mod.build_roadmap(findings_mod.collect_findings(tmp_path))
    assert roadmap["expected_evidence_improvement"] == "no_findings_to_remediate"
    md = remediation_mod.render_markdown(roadmap)
    assert "No actions in this window" in md


def test_owners_grouped(tmp_path: Path) -> None:
    roadmap = remediation_mod.build_roadmap(_findings(tmp_path))
    owners = roadmap["owners_by_category"]
    assert isinstance(owners, dict)
    assert sum(owners.values()) == 3
