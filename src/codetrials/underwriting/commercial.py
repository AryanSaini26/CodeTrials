"""Commercial pilot package and frontend route metadata for v4.7 underwriting."""

from __future__ import annotations

from pydantic import Field

from codetrials.underwriting.models import SourceFreeUnderwritingModel
from codetrials.underwriting.privacy import assert_underwriting_public_artifact


class UnderwritingCommercialOffer(SourceFreeUnderwritingModel):
    """Source-free commercial offer metadata with no customer or revenue claims."""

    offer_id: str
    title: str
    scope: list[str]
    intended_participant: str
    evidence_required: list[str]
    human_decision_owner: str
    planning_price_band: str
    status: str = "planning_hypothesis"
    fabricated_customer_claim: bool = False
    binding_insurance_claim: bool = False
    reason_codes: list[str] = Field(default_factory=lambda: ["UNDERWRITING_TECHNICAL_FACTS_ONLY"])

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(payload, source="underwriting-commercial-offer.json")
        return payload


class UnderwritingFrontendRoute(SourceFreeUnderwritingModel):
    """Frontend route manifest entry for the focused v4.7 UI surface."""

    route: str
    title: str
    purpose: str
    data_boundary: str = "source_free_projection_only"
    reason_codes: list[str] = Field(default_factory=lambda: ["UNDERWRITING_TECHNICAL_FACTS_ONLY"])

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(payload, source="underwriting-frontend-route.json")
        return payload


def build_underwriting_commercial_offers() -> list[UnderwritingCommercialOffer]:
    """Return the v4.7 source-free commercial package catalog."""

    offers = [
        UnderwritingCommercialOffer(
            offer_id="agent-insurability-readiness-assessment",
            title="Agent Insurability Readiness Assessment",
            intended_participant="ai_agent_vendor_or_deploying_enterprise",
            scope=[
                "one_subject_agent",
                "one_deployment_profile",
                "auditops_testing_record",
                "exposure_profile",
                "incident_history_profile",
                "underwriting_evidence_package",
                "readiness_gaps",
            ],
            evidence_required=["agent_risk_submission", "technical_testing_record"],
            human_decision_owner="authorized_external_underwriting_or_business_reviewer",
            planning_price_band="cad_15k_to_35k_hypothesis",
        ),
        UnderwritingCommercialOffer(
            offer_id="broker-mga-evidence-pilot",
            title="Broker or MGA Underwriting Evidence Pilot",
            intended_participant="broker_mga_or_specialty_underwriting_organization",
            scope=[
                "three_to_five_source_free_submissions",
                "appetite_configuration",
                "evidence_verification",
                "conditions_and_referrals",
                "portfolio_summary",
                "continuous_monitoring_demo",
            ],
            evidence_required=["appetite_profile", "evidence_graph", "condition_receipts"],
            human_decision_owner="broker_mga_or_insurer_human_review",
            planning_price_band="cad_50k_to_125k_hypothesis",
        ),
        UnderwritingCommercialOffer(
            offer_id="underwriting-workbench-pilot",
            title="Agent Risk Underwriting Workbench",
            intended_participant="insurer_mga_broker_or_reinsurer",
            scope=[
                "multiple_submissions",
                "appetite_profiles",
                "renewal_workflows",
                "continuous_covenants",
                "portfolio_concentration",
                "claims_evidence_handoff",
            ],
            evidence_required=["signed_records", "portfolio_risk_records", "renewal_packages"],
            human_decision_owner="authorized_underwriting_professional",
            planning_price_band="cad_125k_to_300k_annual_hypothesis",
        ),
        UnderwritingCommercialOffer(
            offer_id="portfolio-risk-intelligence-pilot",
            title="Portfolio Risk Intelligence",
            intended_participant="portfolio_underwriter_reinsurer_or_risk_modeler",
            scope=[
                "portfolio_exposure_normalization",
                "shared_dependency_concentration",
                "scenario_analysis",
                "change_monitoring",
                "aggregate_risk_reporting",
            ],
            evidence_required=["portfolio_inventory", "accumulation_scenarios"],
            human_decision_owner="portfolio_risk_professional",
            planning_price_band="cad_200k_to_500k_annual_hypothesis",
        ),
        UnderwritingCommercialOffer(
            offer_id="data-consortium-design-partner-offer",
            title="Agent Risk Data Consortium Design-Partner Offer",
            intended_participant="consented_data_contributor_or_research_partner",
            scope=[
                "consent_based_deidentified_contribution",
                "aggregate_incident_intelligence",
                "control_effectiveness_benchmarks",
                "exposure_standards",
            ],
            evidence_required=["contribution_consent", "deidentification_result"],
            human_decision_owner="contributor_and_authorized_partner",
            planning_price_band="cad_100k_to_250k_annual_hypothesis",
        ),
    ]
    for offer in offers:
        offer.to_public_dict()
    return offers


def recommended_underwriting_pilot() -> dict[str, object]:
    """Return the recommended first paid pilot scope without claiming observed adoption."""

    payload: dict[str, object] = {
        "pilot_id": "first-underwriting-evidence-pilot",
        "recommended_scope": [
            "one_to_three_ai_agent_submissions",
            "one_appetite_profile",
            "one_technical_testing_record_per_submission",
            "one_evidence_graph",
            "one_conditional_recommendation",
            "one_continuous_monitoring_event",
            "one_portfolio_scenario",
            "one_renewal_or_claims_simulation",
        ],
        "human_commitments_required": [
            "authorized_underwriting_review",
            "written_paid_pilot_scope",
            "payment_commitment",
            "annual_workbench_decision",
        ],
        "status": "planning_hypothesis",
        "privacy": "source-free commercial pilot package; no customer names or revenue claims",
    }
    assert_underwriting_public_artifact(payload, source="underwriting-recommended-pilot.json")
    return payload


def underwriting_frontend_routes() -> list[UnderwritingFrontendRoute]:
    """Return the focused v4.7 frontend route manifest."""

    routes = [
        ("/underwriting", "Underwriting overview", "workflow_summary"),
        ("/underwriting/submissions", "Submissions", "submission_review"),
        ("/underwriting/evidence", "Evidence graph", "evidence_quality_review"),
        ("/underwriting/appetite", "Appetite", "appetite_evaluation"),
        ("/underwriting/conditions", "Conditions", "condition_monitoring"),
        ("/underwriting/records", "Records", "signed_record_review"),
        ("/portfolio-risk", "Portfolio risk", "portfolio_concentration"),
        ("/portfolio-risk/dependencies", "Dependencies", "dependency_concentration"),
        ("/portfolio-risk/scenarios", "Scenarios", "accumulation_scenarios"),
        ("/covenants", "Covenants", "continuous_condition_monitoring"),
        ("/claims-evidence", "Claims evidence", "claims_evidence_package"),
        ("/risk-network", "Risk network", "consent_contribution"),
        ("/risk-network/benchmarks", "Benchmarks", "aggregate_benchmark_reports"),
    ]
    manifest = [
        UnderwritingFrontendRoute(route=route, title=title, purpose=purpose)
        for route, title, purpose in routes
    ]
    for route in manifest:
        route.to_public_dict()
    return manifest
