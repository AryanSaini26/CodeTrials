from __future__ import annotations

import json
from pathlib import Path
from typing import cast

import pytest

from codetrials.underwriting import (
    NORTH_STAR_SCENARIO,
    all_reason_codes,
    build_capability_audit,
    build_integration_map,
    build_product_rfc,
    check_underwriting_public_artifact_tree,
    run_north_star_demo,
    write_north_star_demo,
)
from codetrials.underwriting.privacy import find_raw_underwriting_keys

_REPO = Path(__file__).resolve().parents[1]


def test_capability_audit_maps_reuse_extension_and_deferred_work() -> None:
    audit = build_capability_audit()
    by_id = {item.capability_id: item for item in audit}

    required = {
        "auditops_records",
        "trustops_evidence",
        "exposure_profiles",
        "incident_timelines",
        "continuous_signals",
        "assurance_contracts",
        "passports",
        "decision_receipts",
        "action_permits",
        "control_tower",
        "evidence_router",
        "privacy_guards",
        "reports",
        "apis",
        "sdks",
        "commercial_tooling",
    }

    assert required <= by_id.keys()
    assert by_id["passports"].disposition == "reuse"
    assert by_id["auditops_records"].disposition == "extend"
    assert by_id["apis"].disposition == "defer"
    assert all(item.data_owner for item in audit)
    assert all(item.decision_owner for item in audit)
    assert all(item.privacy_boundary for item in audit)
    assert all(item.test_owner for item in audit)


def test_integration_map_and_product_rfc_are_source_free() -> None:
    integration = build_integration_map()
    rfc = build_product_rfc()

    assert integration["map_id"] == "v47-underwriting-integration-map"
    assert len(cast("list[object]", integration["flow"])) >= 8
    assert rfc["first_wedge"] == "one source-free evidence review for one AI-agent submission"
    terms = {term["term_id"] for term in cast("list[dict[str, object]]", rfc["terms"])}
    assert {
        "participant",
        "applicant",
        "subject_agent",
        "exposure_profile",
        "incident_profile",
        "evidence_graph",
        "appetite_profile",
        "condition",
        "recommendation",
        "portfolio",
        "covenant",
        "renewal",
        "claims_evidence_package",
        "data_contributor",
    } <= terms
    assert find_raw_underwriting_keys(integration) == []
    assert find_raw_underwriting_keys(rfc) == []


def test_north_star_demo_has_required_workflow_and_no_automatic_decision() -> None:
    demo = run_north_star_demo()
    payload = demo.to_public_dict()

    assert payload["scenario"] == NORTH_STAR_SCENARIO
    assert payload["no_automatic_insurance_decision"] is True
    assert payload["binding_decision_owner"] == "authorized human reviewer outside CodeTrials"
    appetite = cast("dict[str, object]", payload["appetite_evaluation"])
    assert appetite["pre_regression_recommendation"] == "within_appetite_with_conditions"
    assert appetite["current_recommendation"] == "refer_to_underwriter"
    conditions = cast("list[dict[str, object]]", payload["conditions"])
    assert any(condition["status"] == "breached" for condition in conditions)
    portfolio = cast("dict[str, object]", payload["portfolio_summary"])
    assert portfolio["status"] == "elevated_concentration"
    assert portfolio["affected_agent_count_bucket"] == "three"
    assert "UNDERWRITING_COVENANT_BREACH" in all_reason_codes()
    assert find_raw_underwriting_keys(payload) == []


def test_north_star_demo_writes_source_free_package(tmp_path: Path) -> None:
    out = write_north_star_demo(tmp_path / "underwriting-demo")
    files = sorted(path.name for path in out.iterdir())

    assert files == [
        "appetite-evaluation.json",
        "evidence-graph.json",
        "portfolio-summary.json",
        "renewal-package.json",
        "signed-change-record.json",
        "submission.json",
        "underwriting-demo-package.json",
    ]
    package = json.loads((out / "underwriting-demo-package.json").read_text(encoding="utf-8"))
    assert package["scenario"] == NORTH_STAR_SCENARIO
    check = check_underwriting_public_artifact_tree(out)
    assert check.status == "passed", [violation.to_public_dict() for violation in check.violations]


def test_north_star_demo_rejects_unknown_scenario_and_symlink_output(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="unknown underwriting demo scenario"):
        run_north_star_demo("unknown")

    real = tmp_path / "real"
    real.mkdir()
    link = tmp_path / "link"
    link.symlink_to(real, target_is_directory=True)
    with pytest.raises(ValueError, match="symlink"):
        write_north_star_demo(link)


def test_phase_one_docs_exist_and_state_boundary() -> None:
    docs = {
        "docs/v4.7/integration-map.md",
        "docs/v4.7/product-rfc.md",
        "docs/v4.7/north-star-demo.md",
        "docs/v4.7/regulated-activity-boundary.md",
    }
    for rel in docs:
        text = (_REPO / rel).read_text(encoding="utf-8")
        assert "CodeTrials" in text
    demo_text = (_REPO / "docs/v4.7/north-star-demo.md").read_text(encoding="utf-8")
    assert "No insurance decision is made automatically" in demo_text
