"""v4.7 source-free product architecture and integration map."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from codetrials.underwriting.models import SourceFreeUnderwritingModel
from codetrials.underwriting.privacy import assert_underwriting_public_artifact

CapabilityDisposition = Literal["reuse", "extend", "defer"]
DuplicateRisk = Literal["low", "medium", "high"]


class CapabilityAuditItem(SourceFreeUnderwritingModel):
    """Reusable CodeTrials capability mapped into the underwriting exchange."""

    capability_id: str
    existing_owner: str
    reuse_path: str
    extension_needed: str
    data_owner: str
    decision_owner: str
    privacy_boundary: str
    test_owner: str
    duplicate_risk: DuplicateRisk = "low"
    disposition: CapabilityDisposition


class IntegrationFlowStep(SourceFreeUnderwritingModel):
    """One source-free step in the v4.7 underwriting evidence flow."""

    sequence: int = Field(ge=1)
    capability_id: str
    input_category: str
    output_category: str
    decision_owner: str
    privacy_boundary: str
    duplicate_risk: DuplicateRisk = "low"


class ProductTerm(SourceFreeUnderwritingModel):
    """RFC definition for the v4.7 product language."""

    term_id: str
    definition: str
    decision_owner: str
    privacy_boundary: str


def build_capability_audit() -> list[CapabilityAuditItem]:
    """Return the v4.7 reuse/extend/defer map for existing CodeTrials systems."""

    items = [
        CapabilityAuditItem(
            capability_id="auditops_records",
            existing_owner="codetrials.auditops",
            reuse_path="reuse signed technical testing record generation",
            extension_needed="attach evidence-status buckets to underwriting submissions",
            data_owner="submission participant",
            decision_owner="authorized reviewer",
            privacy_boundary="hashes, categories, reason codes, and freshness only",
            test_owner="tests/test_auditops_*",
            disposition="extend",
        ),
        CapabilityAuditItem(
            capability_id="trustops_evidence",
            existing_owner="codetrials.trustops",
            reuse_path="reuse evidence graph, review exchange, and trust-center projections",
            extension_needed="add underwriting evidence graph projection",
            data_owner="evidence participant",
            decision_owner="authorized reviewer",
            privacy_boundary="source-free evidence references and control categories",
            test_owner="tests/test_trustops_*",
            disposition="extend",
        ),
        CapabilityAuditItem(
            capability_id="exposure_profiles",
            existing_owner="codetrials.exposure",
            reuse_path="reuse authority, tool, dependency, and blast-radius categories",
            extension_needed="normalize into underwriting exposure taxonomy",
            data_owner="submission participant",
            decision_owner="authorized reviewer",
            privacy_boundary="exposure buckets; no repositories, paths, or private endpoints",
            test_owner="tests/test_exposure_*",
            disposition="extend",
        ),
        CapabilityAuditItem(
            capability_id="incident_timelines",
            existing_owner="codetrials.incident",
            reuse_path="reuse near-miss and incident reconstruction artifacts",
            extension_needed="map incident categories and impact buckets",
            data_owner="incident participant",
            decision_owner="authorized reviewer",
            privacy_boundary=(
                "incident category, impact bucket, frequency bucket, and evidence hash"
            ),
            test_owner="tests/test_incident_*",
            disposition="extend",
        ),
        CapabilityAuditItem(
            capability_id="continuous_signals",
            existing_owner="codetrials.signals",
            reuse_path="reuse freshness, conformance, and delivery metadata",
            extension_needed="project condition-monitoring deltas into covenants",
            data_owner="monitoring participant",
            decision_owner="authorized reviewer",
            privacy_boundary="condition status and technical evidence hashes",
            test_owner="tests/test_signals_*",
            disposition="extend",
        ),
        CapabilityAuditItem(
            capability_id="assurance_contracts",
            existing_owner="codetrials.contracts",
            reuse_path="reuse assurance objective and renewal comparison primitives",
            extension_needed="rename public outputs to technical conditions and covenants",
            data_owner="submission participant",
            decision_owner="authorized reviewer",
            privacy_boundary="control categories and condition status only",
            test_owner="tests/test_contracts_*",
            disposition="extend",
        ),
        CapabilityAuditItem(
            capability_id="passports",
            existing_owner="codetrials.exchange.passport",
            reuse_path="reuse subject identity and posture envelopes",
            extension_needed="reference agent passports from risk submissions",
            data_owner="agent participant",
            decision_owner="authorized reviewer",
            privacy_boundary="subject hash, issuer hash, posture bucket, and revocation category",
            test_owner="tests/test_v43_passport.py",
            disposition="reuse",
        ),
        CapabilityAuditItem(
            capability_id="decision_receipts",
            existing_owner="codetrials.exchange.admission",
            reuse_path="reuse non-binding decision receipt envelope pattern",
            extension_needed="label outputs as appetite recommendations only",
            data_owner="review participant",
            decision_owner="authorized reviewer",
            privacy_boundary="recommendation enum, reason codes, and record hash",
            test_owner="tests/test_v43_admission.py",
            disposition="extend",
        ),
        CapabilityAuditItem(
            capability_id="action_permits",
            existing_owner="codetrials.exchange.permits",
            reuse_path="reuse time-bounded control authorization metadata",
            extension_needed="represent monitored required controls as conditions",
            data_owner="monitoring participant",
            decision_owner="authorized reviewer",
            privacy_boundary="condition category, expiry bucket, and status only",
            test_owner="tests/test_v43_admission.py",
            disposition="extend",
        ),
        CapabilityAuditItem(
            capability_id="control_tower",
            existing_owner="codetrials.control_tower",
            reuse_path="reuse control coverage and source-free reporting patterns",
            extension_needed="add underwriting-specific control summary projection",
            data_owner="control participant",
            decision_owner="authorized reviewer",
            privacy_boundary="control categories and gaps only",
            test_owner="tests/test_control_tower_*",
            disposition="extend",
        ),
        CapabilityAuditItem(
            capability_id="evidence_router",
            existing_owner="codetrials.evidence_router",
            reuse_path="reuse artifact routing and proof packaging",
            extension_needed="route underwriting evidence package artifacts",
            data_owner="artifact participant",
            decision_owner="authorized reviewer",
            privacy_boundary="manifest, artifact hashes, sizes, and reason codes",
            test_owner="tests/test_evidence_router_*",
            disposition="extend",
        ),
        CapabilityAuditItem(
            capability_id="privacy_guards",
            existing_owner="codetrials.underwriting.privacy",
            reuse_path="reuse and harden source-free public artifact checks",
            extension_needed="add underwriting raw-field and regulated-activity guard",
            data_owner="local participant",
            decision_owner="CodeTrials boundary guard",
            privacy_boundary="reject private fields before public persistence",
            test_owner="tests/test_underwriting_foundation.py",
            disposition="reuse",
        ),
        CapabilityAuditItem(
            capability_id="reports",
            existing_owner="codetrials.reporting",
            reuse_path="reuse offline report and Markdown export style",
            extension_needed="render underwriting record, portfolio, renewal, and condition views",
            data_owner="artifact participant",
            decision_owner="authorized reviewer",
            privacy_boundary="source-free public outputs only",
            test_owner="tests/test_report.py",
            disposition="extend",
        ),
        CapabilityAuditItem(
            capability_id="apis",
            existing_owner="codetrials.api",
            reuse_path="reuse local-first API object and dashboard conventions",
            extension_needed="add underwriting endpoints after storage is defined",
            data_owner="repository owner",
            decision_owner="authorized reviewer",
            privacy_boundary="repository-rooted, traversal-safe artifact access",
            test_owner="tests/test_runtime_api.py",
            disposition="defer",
            duplicate_risk="medium",
        ),
        CapabilityAuditItem(
            capability_id="sdks",
            existing_owner="codetrials.adapters.sdk",
            reuse_path="reuse typed local client patterns",
            extension_needed="add underwriting client after public API stabilizes",
            data_owner="repository owner",
            decision_owner="authorized reviewer",
            privacy_boundary="source-free models only",
            test_owner="tests/test_*_sdk.py",
            disposition="defer",
            duplicate_risk="medium",
        ),
        CapabilityAuditItem(
            capability_id="commercial_tooling",
            existing_owner="codetrials.market and codetrials.company",
            reuse_path="reuse readiness, proof, and data-room packaging patterns",
            extension_needed="separate human commercial evidence from technical readiness",
            data_owner="private workspace owner",
            decision_owner="human founder or operator",
            privacy_boundary="private evidence never enters public reports",
            test_owner="tests/test_market_*",
            disposition="extend",
        ),
    ]
    for item in items:
        assert_underwriting_public_artifact(
            item.model_dump(mode="json"),
            source=f"underwriting-capability-{item.capability_id}.json",
        )
    return items


def build_integration_map() -> dict[str, object]:
    """Return the source-free v4.7 system integration map."""

    flow = [
        IntegrationFlowStep(
            sequence=1,
            capability_id="agent_risk_submission",
            input_category="anonymous participant and agent categories",
            output_category="standardized submission",
            decision_owner="submission participant",
            privacy_boundary="anonymous IDs and exposure categories only",
        ),
        IntegrationFlowStep(
            sequence=2,
            capability_id="auditops_records",
            input_category="technical testing evidence category",
            output_category="verified evidence status",
            decision_owner="authorized reviewer",
            privacy_boundary="record hash, freshness, and result buckets",
        ),
        IntegrationFlowStep(
            sequence=3,
            capability_id="exposure_profiles",
            input_category="authority, tool, dependency, and data-sensitivity categories",
            output_category="normalized exposure profile",
            decision_owner="authorized reviewer",
            privacy_boundary="buckets only",
        ),
        IntegrationFlowStep(
            sequence=4,
            capability_id="incident_timelines",
            input_category="incident and near-miss categories",
            output_category="incident profile",
            decision_owner="authorized reviewer",
            privacy_boundary="impact bucket and frequency bucket only",
        ),
        IntegrationFlowStep(
            sequence=5,
            capability_id="trustops_evidence",
            input_category="technical evidence graph",
            output_category="underwriting evidence graph",
            decision_owner="authorized reviewer",
            privacy_boundary="source-free nodes and hashes",
        ),
        IntegrationFlowStep(
            sequence=6,
            capability_id="decision_receipts",
            input_category="participant configured appetite profile",
            output_category="eligibility and referral recommendation",
            decision_owner="authorized reviewer",
            privacy_boundary="recommendation enum and reason codes",
        ),
        IntegrationFlowStep(
            sequence=7,
            capability_id="action_permits",
            input_category="required control categories",
            output_category="condition and covenant status",
            decision_owner="authorized reviewer",
            privacy_boundary="condition category and status only",
        ),
        IntegrationFlowStep(
            sequence=8,
            capability_id="reports",
            input_category=(
                "evidence, recommendation, conditions, portfolio, and renewal categories"
            ),
            output_category="signed evidence record and source-free report",
            decision_owner="authorized reviewer",
            privacy_boundary="public package excludes private participant material",
        ),
    ]
    payload: dict[str, object] = {
        "schema_version": "4.7",
        "map_id": "v47-underwriting-integration-map",
        "capabilities": [item.model_dump(mode="json") for item in build_capability_audit()],
        "flow": [step.model_dump(mode="json") for step in flow],
        "boundary": (
            "CodeTrials supplies technical facts, evidence provenance, analytics, explanations, "
            "and decision support; binding choices stay outside CodeTrials."
        ),
        "privacy": "source-free integration map; no private participant data",
    }
    assert_underwriting_public_artifact(payload, source="underwriting-integration-map.json")
    return payload


def build_product_rfc() -> dict[str, object]:
    """Return source-free RFC terms for the v4.7 product architecture."""

    terms = [
        _term("participant", "An entity contributing or reviewing source-free technical evidence."),
        _term("applicant", "The anonymous party requesting technical evidence review."),
        _term("policyholder_category", "A deployment role bucket used for analysis only."),
        _term("subject_agent", "The anonymous AI agent or agent system being evaluated."),
        _term(
            "broker",
            "A human intermediary category that may review evidence outside CodeTrials.",
        ),
        _term("underwriter", "A human reviewer category that retains all binding authority."),
        _term("insurer", "A carrier category that may define appetite outside CodeTrials."),
        _term(
            "mga",
            "A program administrator category that may define workflows outside CodeTrials.",
        ),
        _term("reinsurer", "A portfolio reviewer category that may analyze aggregate exposure."),
        _term(
            "submission",
            "A standardized source-free package of agent and deployment categories.",
        ),
        _term(
            "exposure_profile",
            "Normalized authority, tool, data, dependency, and action categories.",
        ),
        _term(
            "incident_profile",
            "Near-miss and incident categories with frequency and impact buckets.",
        ),
        _term(
            "evidence_graph",
            "Hash-linked technical evidence nodes and their verification status.",
        ),
        _term(
            "appetite_profile",
            "Participant-configured rules for referral and required conditions.",
        ),
        _term("condition", "A technical control requirement tracked with a source-free status."),
        _term("recommendation", "A non-binding appetite/referral output for human review."),
        _term(
            "portfolio",
            "A source-free aggregate view of dependency and exposure concentration.",
        ),
        _term("covenant", "A recurring technical condition monitored after review."),
        _term("renewal", "A later comparison of evidence status and condition changes."),
        _term(
            "claims_evidence_package",
            "A technical incident evidence package for authorized review.",
        ),
        _term(
            "data_contributor",
            "An opt-in participant sharing deidentified aggregate categories.",
        ),
    ]
    payload: dict[str, object] = {
        "schema_version": "4.7",
        "rfc_id": "v47-underwriting-product-rfc",
        "personas": [
            "agent_vendor",
            "deploying_enterprise",
            "assurance_partner",
            "broker",
            "mga",
            "insurer",
            "reinsurer",
            "risk_modeler",
        ],
        "first_wedge": "one source-free evidence review for one AI-agent submission",
        "non_goals": [
            "insurance_marketplace",
            "pricing_engine",
            "coverage_advice",
            "binding_authority",
            "claims_adjudication",
        ],
        "success_metrics": [
            "human evidence request converted",
            "source-free package accepted for review",
            "condition monitoring cycle completed",
            "renewal delta explained",
            "no boundary violation",
        ],
        "terms": [term.model_dump(mode="json") for term in terms],
        "privacy": "source-free RFC with category-only language",
    }
    assert_underwriting_public_artifact(payload, source="underwriting-product-rfc.json")
    return payload


def _term(term_id: str, definition: str) -> ProductTerm:
    term = ProductTerm(
        term_id=term_id,
        definition=definition,
        decision_owner="authorized human reviewer",
        privacy_boundary="source-free category language only",
    )
    assert_underwriting_public_artifact(
        term.model_dump(mode="json"),
        source=f"underwriting-rfc-term-{term_id}.json",
    )
    return term
