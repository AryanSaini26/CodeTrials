from __future__ import annotations

from typing import cast

from codetrials.underwriting import (
    ACCUMULATION_SCENARIOS,
    CONCENTRATION_DIMENSIONS,
    analyze_portfolio_concentrations,
    assert_underwriting_public_artifact,
    build_accumulation_scenarios,
    build_fixture_submission,
    build_portfolio_inventory,
    compare_portfolios,
    project_exposure_from_submission,
    sign_portfolio_risk_record,
    verify_portfolio_risk_record,
)


def _submission(
    submission_id: str,
    *,
    model_family: str = "model-family-a",
    cloud: bool = True,
    identity: bool = True,
    mcp: bool = True,
    authority: str = "repository_write_with_review",
):
    dependencies = ["foundation_model"]
    if cloud:
        dependencies.append("cloud_provider")
    if identity:
        dependencies.append("identity_provider")
    if mcp:
        dependencies.append("mcp_server")
    return build_fixture_submission(
        submission_id=submission_id,
        subject_agent={
            "agent_category": "coding_agent",
            "agent_version_hash": f"sha256:{submission_id}-agent",
            "agent_card_hash": f"sha256:{submission_id}-card",
            "model_family": model_family,
            "agent_vendor_category": "vendor_bucket_a",
        },
        deployment_context={
            "deployment_category": "enterprise_developer_workflow",
            "production_reach": "limited",
            "industry_bucket": "software",
            "geography_bucket": "north_america",
            "customer_reach": "internal_users",
        },
        delegated_authority={
            "authority_category": authority,
            "authority_envelope_hash": f"sha256:{submission_id}-authority",
        },
        dependencies={"dependency_categories": dependencies},
    )


def test_portfolio_inventory_and_dimensions_are_source_free() -> None:
    submissions = [_submission("submission-a"), _submission("submission-b", mcp=False)]
    exposures = [project_exposure_from_submission(submission) for submission in submissions]

    inventory = build_portfolio_inventory(
        submissions=submissions,
        exposures=exposures,
        portfolio_id="portfolio-demo",
    )

    assert inventory.item_count == 2
    dimensions = inventory.items[0]["dimensions"]
    assert isinstance(dimensions, dict)
    dimension_keys = {str(key) for key in cast("dict[object, object]", dimensions)}
    assert set(CONCENTRATION_DIMENSIONS) <= dimension_keys
    assert inventory.source_hashes
    assert_underwriting_public_artifact(inventory.to_public_dict(), source="inventory-test")


def test_concentration_analysis_uses_categories_not_probabilities() -> None:
    submissions = [_submission(f"submission-{index}") for index in range(1, 4)]
    exposures = [project_exposure_from_submission(submission) for submission in submissions]
    inventory = build_portfolio_inventory(submissions=submissions, exposures=exposures)

    concentration = analyze_portfolio_concentrations(inventory)

    critical = [
        finding
        for finding in concentration.findings
        if finding["dimension"] == "foundation_model_provider"
        and finding["bucket"] == "present"
    ]
    assert critical[0]["concentration_category"] == "critical"
    assert concentration.overall_status == "critical_concentration"
    assert concentration.probability_claim is False
    assert_underwriting_public_artifact(concentration.to_public_dict(), source="concentration-test")


def test_accumulation_scenarios_cover_initial_catalog_with_controls() -> None:
    submissions = [_submission(f"submission-{index}") for index in range(1, 4)]
    inventory = build_portfolio_inventory(submissions=submissions)
    concentration = analyze_portfolio_concentrations(inventory)

    scenarios = build_accumulation_scenarios(
        inventory=inventory,
        concentration=concentration,
        existing_controls=["human_approval", "tool_authorization"],
    )

    assert {scenario.scenario_kind for scenario in scenarios} == set(ACCUMULATION_SCENARIOS)
    compromised_mcp = next(
        scenario
        for scenario in scenarios
        if scenario.scenario_kind == "compromised_mcp_server"
    )
    assert compromised_mcp.affected_portfolio_bucket == "present"
    assert compromised_mcp.missing_controls
    assert compromised_mcp.probability_claim is False
    assert_underwriting_public_artifact(compromised_mcp.to_public_dict(), source="scenario-test")


def test_portfolio_comparison_detects_concentration_increases() -> None:
    previous_submissions = [
        _submission("submission-a", model_family="model-family-a"),
        _submission("submission-b", model_family="model-family-b", cloud=False),
    ]
    current_submissions = [
        _submission("submission-a", model_family="model-family-a"),
        _submission("submission-b", model_family="model-family-a"),
        _submission("submission-c", model_family="model-family-a"),
    ]
    previous = analyze_portfolio_concentrations(
        build_portfolio_inventory(
            submissions=previous_submissions,
            portfolio_id="portfolio-previous",
        )
    )
    current = analyze_portfolio_concentrations(
        build_portfolio_inventory(
            submissions=current_submissions,
            portfolio_id="portfolio-current",
        )
    )

    comparison = compare_portfolios(
        baseline=previous,
        current=current,
        comparison_kind="current_vs_previous",
    )

    assert comparison.concentration_increases
    assert any("model_family:model-family-a" in item for item in comparison.changed_dimensions)
    assert_underwriting_public_artifact(comparison.to_public_dict(), source="comparison-test")


def test_signed_portfolio_risk_record_verifies_and_disclaims_models() -> None:
    submissions = [_submission(f"submission-{index}") for index in range(1, 4)]
    inventory = build_portfolio_inventory(submissions=submissions)
    concentration = analyze_portfolio_concentrations(inventory)
    scenarios = build_accumulation_scenarios(
        inventory=inventory,
        concentration=concentration,
        existing_controls=["human_approval"],
    )
    record = sign_portfolio_risk_record(
        inventory=inventory,
        concentration=concentration,
        scenarios=scenarios,
    )

    assert record.capital_model_claim is False
    assert record.actuarial_model_claim is False
    assert len(record.scenario_hashes) == len(ACCUMULATION_SCENARIOS)
    assert verify_portfolio_risk_record(record)
    assert not verify_portfolio_risk_record(record.model_copy(update={"signature": "sha256:x"}))
    assert_underwriting_public_artifact(record.to_public_dict(), source="record-test")
