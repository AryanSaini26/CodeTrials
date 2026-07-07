# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 37-40: benchmark suite, demo fixtures, demo pack, pilot package."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.adr.benchmark_suite import (
    BENCHMARK_SCENARIOS,
    benchmark_report,
    run_benchmark,
)
from codetrials.adr.common import find_forbidden_keys
from codetrials.adr.demo_fixture import DEMO_SCENARIOS, build_demo_fixture
from codetrials.adr.demo_pack import demo_pack_files, generate_demo_pack
from codetrials.adr.pilot import PILOT_FILES, build_pilot_package, build_pilot_report
from codetrials.adr.proof import proof_from_dict, verify_proof

# --- benchmark --------------------------------------------------------------

def test_all_benchmarks_match() -> None:
    cases = run_benchmark("all")
    assert len(cases) == len(BENCHMARK_SCENARIOS)
    unmatched = [c.scenario for c in cases if not c.matched]
    assert not unmatched, unmatched


def test_benchmark_groups_run() -> None:
    for group in ("mcp-mvp", "github-ci-mvp", "skillchain-workgraph-mvp", "response-mvp"):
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
        assert find_forbidden_keys(fixture["incidents"]) == []


def test_risky_agent_session_matches_expected() -> None:
    fixture = build_demo_fixture("risky-agent-session")
    incidents = fixture["incidents"]["incidents"]
    categories = {inc["incident_category"] for inc in incidents}
    assert fixture["expected_incident_category"] in categories
    # honest signals: unsigned tool, secret->network, ci suppression, revoked skill
    signals = set(fixture["sessions"]["sessions"][0]["signals"])
    assert "secret_to_network_flow" in signals
    assert "revoked_skill_used" in signals


def test_demo_fixture_no_forbidden_data() -> None:
    fixture = build_demo_fixture("mcp-secret-exfiltration")
    assert "password" not in json.dumps(fixture)


def test_demo_fixture_proof_tamper_fails() -> None:
    fixture = build_demo_fixture("credential-scope-escape")
    raw = dict(fixture["proof"])  # type: ignore[arg-type]
    raw["incidents_hash"] = "deadbeef"
    assert not verify_proof(proof_from_dict(raw))


# --- demo pack --------------------------------------------------------------

def test_demo_pack_generates_all_files(tmp_path: Path) -> None:
    out = generate_demo_pack("risky-agent-session", tmp_path / "demo")
    for name in demo_pack_files():
        assert (out / name).is_file(), name
    assert (out / "screenshots" / "README.md").is_file()


def test_demo_pack_no_fake_claims(tmp_path: Path) -> None:
    out = generate_demo_pack("risky-agent-session", tmp_path / "demo")
    readme = (out / "README.md").read_text(encoding="utf-8").lower()
    assert "local demo" in readme
    assert "revenue" not in readme
    proof = json.loads((out / "14-adr-proof.json").read_text(encoding="utf-8"))
    assert verify_proof(proof_from_dict(proof))


# --- pilot ------------------------------------------------------------------

def test_pilot_package_generates(tmp_path: Path) -> None:
    out = build_pilot_package(tmp_path / "pilot")
    for name in PILOT_FILES:
        assert (out / name).is_file(), name


def test_pilot_has_buyer_and_faq(tmp_path: Path) -> None:
    out = build_pilot_package(tmp_path / "pilot")
    one_pager = (out / "buyer-one-pager.md").read_text(encoding="utf-8")
    assert "Detection & Response" in one_pager or "Agent Detection" in one_pager
    faq = (out / "security-review-faq.md").read_text(encoding="utf-8")
    assert "confirm-gated" in faq
    proof = json.loads((out / "sample-proof.json").read_text(encoding="utf-8"))
    assert verify_proof(proof_from_dict(proof))


def test_pilot_report(tmp_path: Path) -> None:
    path = build_pilot_report(tmp_path / "report.html")
    assert path.is_file()
    assert "Agent Detection" in path.read_text(encoding="utf-8")
