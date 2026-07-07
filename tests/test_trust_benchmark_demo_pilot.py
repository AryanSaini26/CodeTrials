# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 31-34: benchmark suite, demo fixtures, demo pack, pilot package."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.trust.benchmark_suite import (
    BENCHMARK_SCENARIOS,
    benchmark_report,
    run_benchmark,
)
from codetrials.trust.common import find_forbidden_keys
from codetrials.trust.demo_fixture import DEMO_SCENARIOS, build_demo_fixture
from codetrials.trust.demo_pack import demo_pack_files, generate_demo_pack
from codetrials.trust.pilot import PILOT_FILES, build_pilot_package, build_pilot_report
from codetrials.trust.proof import proof_from_dict, verify_proof

# --- benchmark --------------------------------------------------------------

def test_all_benchmarks_match() -> None:
    cases = run_benchmark("all")
    assert len(cases) == len(BENCHMARK_SCENARIOS)
    unmatched = [c.scenario for c in cases if not c.matched]
    assert not unmatched, unmatched


def test_benchmark_groups_run() -> None:
    for group in ("evidence-mvp", "framework-mapping-mvp", "questionnaire-mvp"):
        cases = run_benchmark(group)
        assert cases
        assert all(c.matched for c in cases), group


def test_benchmark_report_labeled() -> None:
    report = benchmark_report(run_benchmark("all"))
    assert report["mode"] == "local_demo"
    assert report["matched"] == report["total"]
    assert find_forbidden_keys(report) == []


# --- demo fixtures ----------------------------------------------------------

def test_all_demo_fixtures_valid() -> None:
    for scenario in DEMO_SCENARIOS:
        fixture = build_demo_fixture(scenario)
        assert fixture["proof_valid"] is True
        assert find_forbidden_keys(fixture["evaluation"]) == []


def test_governance_review_scenario() -> None:
    fixture = build_demo_fixture("ai-agent-governance-review")
    assert fixture["score"]["overall_bucket"] in ("high", "medium")
    assert fixture["framework_map"]["framework_id"] == "iso-42001"


def test_missing_evidence_scenario_has_gaps() -> None:
    fixture = build_demo_fixture("missing-evidence-gaps")
    assert fixture["gaps"]["gap_count"] > 0
    assert fixture["score"]["overall_bucket"] in ("low", "unknown", "medium")


def test_demo_fixture_no_forbidden_data() -> None:
    fixture = build_demo_fixture("customer-security-review")
    assert "password" not in json.dumps(fixture)


def test_demo_fixture_proof_tamper_fails() -> None:
    fixture = build_demo_fixture("ai-agent-governance-review")
    raw = dict(fixture["proof"])  # type: ignore[arg-type]
    raw["trust_score_hash"] = "deadbeef"
    assert not verify_proof(proof_from_dict(raw))


# --- demo pack --------------------------------------------------------------

def test_demo_pack_generates_all_files(tmp_path: Path) -> None:
    out = generate_demo_pack("ai-agent-governance-review", tmp_path / "demo")
    for name in demo_pack_files():
        assert (out / name).is_file(), name
    assert (out / "13-audit-package" / "README.md").is_file()
    assert (out / "screenshots" / "README.md").is_file()


def test_demo_pack_no_fake_claims(tmp_path: Path) -> None:
    out = generate_demo_pack("ai-agent-governance-review", tmp_path / "demo")
    readme = (out / "README.md").read_text(encoding="utf-8").lower()
    assert "local demo" in readme
    assert "not a certification" in readme
    assert "revenue" not in readme
    proof = json.loads((out / "14-trust-proof.json").read_text(encoding="utf-8"))
    assert verify_proof(proof_from_dict(proof))


# --- pilot ------------------------------------------------------------------

def test_pilot_package_generates(tmp_path: Path) -> None:
    out = build_pilot_package(tmp_path / "pilot")
    for name in PILOT_FILES:
        assert (out / name).is_file(), name
    assert (out / "sample-audit-package" / "README.md").is_file()


def test_pilot_has_buyer_and_faq(tmp_path: Path) -> None:
    out = build_pilot_package(tmp_path / "pilot")
    one_pager = (out / "buyer-one-pager.md").read_text(encoding="utf-8")
    assert "Trust Center" in one_pager
    faq = (out / "security-review-faq.md").read_text(encoding="utf-8").lower()
    assert "not" in faq and "certification" in faq
    proof = json.loads((out / "sample-trust-proof.json").read_text(encoding="utf-8"))
    assert verify_proof(proof_from_dict(proof))


def test_pilot_report(tmp_path: Path) -> None:
    path = build_pilot_report(tmp_path / "report.html")
    assert path.is_file()
    assert "Governance Report" in path.read_text(encoding="utf-8")
