"""Source-free portfolio and accumulation-risk records for v4.7 underwriting."""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from collections.abc import Mapping, Sequence
from typing import Literal, cast

from pydantic import BaseModel, ConfigDict, Field

from codetrials.underwriting.exposure import UnderwritingExposureProfile
from codetrials.underwriting.models import PortfolioStatus, SourceFreeUnderwritingModel
from codetrials.underwriting.privacy import assert_underwriting_public_artifact
from codetrials.underwriting.submission import AgentRiskSubmission

ConcentrationDimension = Literal[
    "foundation_model_provider",
    "model_family",
    "cloud_provider",
    "identity_provider",
    "mcp_server",
    "agent_vendor",
    "critical_library",
    "data_provider",
    "industry",
    "action_profile",
    "geography_bucket",
    "authority_category",
    "customer_impact_category",
]

ConcentrationCategory = Literal[
    "none",
    "low",
    "moderate",
    "elevated",
    "critical",
    "insufficient_data",
]

PortfolioComparisonKind = Literal[
    "current_vs_previous",
    "pre_condition_vs_post_condition",
    "pre_remediation_vs_post_remediation",
    "current_vs_renewal",
    "alternative_appetite_profiles",
]

AccumulationScenarioKind = Literal[
    "shared_foundation_model_outage",
    "shared_model_regression",
    "prompt_injection_campaign",
    "compromised_mcp_server",
    "identity_provider_outage",
    "cloud_region_outage",
    "tool_supply_chain_compromise",
    "critical_dependency_vulnerability",
    "multi_agent_coordination_failure",
    "vendor_signing_key_compromise",
    "shared_data_provider_corruption",
    "widespread_permission_expansion_bug",
]

CONCENTRATION_DIMENSIONS: tuple[ConcentrationDimension, ...] = (
    "foundation_model_provider",
    "model_family",
    "cloud_provider",
    "identity_provider",
    "mcp_server",
    "agent_vendor",
    "critical_library",
    "data_provider",
    "industry",
    "action_profile",
    "geography_bucket",
    "authority_category",
    "customer_impact_category",
)

ACCUMULATION_SCENARIOS: tuple[AccumulationScenarioKind, ...] = (
    "shared_foundation_model_outage",
    "shared_model_regression",
    "prompt_injection_campaign",
    "compromised_mcp_server",
    "identity_provider_outage",
    "cloud_region_outage",
    "tool_supply_chain_compromise",
    "critical_dependency_vulnerability",
    "multi_agent_coordination_failure",
    "vendor_signing_key_compromise",
    "shared_data_provider_corruption",
    "widespread_permission_expansion_bug",
)


class PortfolioExposureItem(BaseModel):
    """One source-free portfolio exposure item."""

    model_config = ConfigDict(extra="forbid")

    item_id: str
    submission_id: str
    exposure_profile_id: str | None
    dimensions: dict[str, str]
    source_hashes: list[str]


class UnderwritingPortfolioInventory(SourceFreeUnderwritingModel):
    """Source-free portfolio inventory aggregated from submissions and exposure profiles."""

    portfolio_id: str
    items: list[dict[str, object]]
    item_count: int
    source_hashes: list[str]
    limitations: list[str]
    reason_codes: list[str] = Field(default_factory=lambda: ["UNDERWRITING_TECHNICAL_FACTS_ONLY"])

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(payload, source="underwriting-portfolio-inventory.json")
        return payload


class PortfolioConcentrationFinding(BaseModel):
    """Source-free concentration finding for one dimension and bucket."""

    model_config = ConfigDict(extra="forbid")

    dimension: ConcentrationDimension
    bucket: str
    count: int
    share_bucket: str
    concentration_category: ConcentrationCategory
    reason_codes: list[str]


class PortfolioConcentrationSummary(SourceFreeUnderwritingModel):
    """Concentration summary without actuarial probability claims."""

    portfolio_id: str
    findings: list[dict[str, object]]
    overall_status: PortfolioStatus
    probability_claim: Literal[False] = False
    reason_codes: list[str] = Field(
        default_factory=lambda: ["UNDERWRITING_PORTFOLIO_CONCENTRATION"]
    )

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(
            payload, source="underwriting-portfolio-concentration.json"
        )
        return payload


class AccumulationScenario(SourceFreeUnderwritingModel):
    """Safe accumulation scenario with controls and limitations."""

    scenario_id: str
    scenario_kind: AccumulationScenarioKind
    affected_portfolio_bucket: str
    potential_impact_bucket: Literal["low", "medium", "high", "critical", "unknown"]
    existing_controls: list[str]
    missing_controls: list[str]
    concentration_category: ConcentrationCategory
    recommended_investigation: str
    limitations: list[str]
    probability_claim: Literal[False] = False
    reason_codes: list[str] = Field(
        default_factory=lambda: ["UNDERWRITING_TECHNICAL_FACTS_ONLY"]
    )

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(
            payload, source="underwriting-accumulation-scenario.json"
        )
        return payload


class PortfolioComparison(SourceFreeUnderwritingModel):
    """Source-free comparison between two portfolio states."""

    comparison_id: str
    comparison_kind: PortfolioComparisonKind
    baseline_portfolio_id: str
    current_portfolio_id: str
    changed_dimensions: list[str]
    concentration_increases: list[str]
    concentration_decreases: list[str]
    limitations: list[str]
    reason_codes: list[str] = Field(
        default_factory=lambda: ["UNDERWRITING_TECHNICAL_FACTS_ONLY"]
    )

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(
            payload, source="underwriting-portfolio-comparison.json"
        )
        return payload


class SignedPortfolioRiskRecord(SourceFreeUnderwritingModel):
    """Signed source-free Portfolio Risk Record."""

    record_id: str
    portfolio_id: str
    inventory_hash: str
    concentration_hash: str
    scenario_hashes: list[str]
    comparison_hash: str | None = None
    capital_model_claim: Literal[False] = False
    actuarial_model_claim: Literal[False] = False
    record_hash: str
    signature_algorithm: Literal["fixture-sha256"] = "fixture-sha256"
    signature: str
    reason_codes: list[str] = Field(
        default_factory=lambda: ["UNDERWRITING_PORTFOLIO_CONCENTRATION"]
    )

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(
            payload, source="underwriting-portfolio-risk-record.json"
        )
        return payload


def build_portfolio_inventory(
    *,
    submissions: Sequence[AgentRiskSubmission],
    exposures: Sequence[UnderwritingExposureProfile] = (),
    portfolio_id: str = "portfolio-anon-001",
) -> UnderwritingPortfolioInventory:
    """Aggregate source-free exposure facts across submissions."""

    exposure_by_submission = {exposure.submission_id: exposure for exposure in exposures}
    items: list[PortfolioExposureItem] = []
    for index, submission in enumerate(submissions, start=1):
        exposure = exposure_by_submission.get(submission.submission_id)
        dimensions = _portfolio_dimensions(submission, exposure)
        source_hashes = [_hash_obj(submission.to_public_dict())]
        if exposure is not None:
            source_hashes.append(_hash_obj(exposure.to_public_dict()))
        items.append(
            PortfolioExposureItem(
                item_id=f"portfolio-item-{index:03d}",
                submission_id=submission.submission_id,
                exposure_profile_id=exposure.exposure_profile_id if exposure else None,
                dimensions=dimensions,
                source_hashes=sorted(source_hashes),
            )
        )
    payloads = [item.model_dump(mode="json") for item in items]
    inventory = UnderwritingPortfolioInventory(
        portfolio_id=portfolio_id,
        items=payloads,
        item_count=len(payloads),
        source_hashes=sorted({source_hash for item in items for source_hash in item.source_hashes}),
        limitations=["source_free_portfolio_buckets", "no_actuarial_probability_claims"],
    )
    inventory.to_public_dict()
    return inventory


def analyze_portfolio_concentrations(
    inventory: UnderwritingPortfolioInventory,
) -> PortfolioConcentrationSummary:
    """Analyze concentration categories and ranges for every portfolio dimension."""

    findings: list[PortfolioConcentrationFinding] = []
    total = max(inventory.item_count, 1)
    for dimension in CONCENTRATION_DIMENSIONS:
        buckets = Counter(
            str(_item_dimensions(item).get(dimension, "unknown")) for item in inventory.items
        )
        for bucket, count in sorted(buckets.items()):
            category = _concentration_category(count, total)
            findings.append(
                PortfolioConcentrationFinding(
                    dimension=dimension,
                    bucket=bucket,
                    count=count,
                    share_bucket=_share_bucket(count, total),
                    concentration_category=category,
                    reason_codes=_concentration_reason_codes(category),
                )
            )
    overall = _portfolio_status([finding.concentration_category for finding in findings])
    summary = PortfolioConcentrationSummary(
        portfolio_id=inventory.portfolio_id,
        findings=[finding.model_dump(mode="json") for finding in findings],
        overall_status=overall,
    )
    summary.to_public_dict()
    return summary


def build_accumulation_scenarios(
    *,
    inventory: UnderwritingPortfolioInventory,
    concentration: PortfolioConcentrationSummary,
    existing_controls: Sequence[str] = (),
) -> list[AccumulationScenario]:
    """Build safe accumulation scenarios for portfolio review."""

    control_set = set(existing_controls)
    max_category = _max_concentration_category(concentration)
    scenarios: list[AccumulationScenario] = []
    for scenario_kind in ACCUMULATION_SCENARIOS:
        affected_bucket = _scenario_bucket(scenario_kind, concentration)
        required_controls = _scenario_required_controls(scenario_kind)
        missing_controls = sorted(set(required_controls) - control_set)
        impact = _scenario_impact(max_category, missing_controls)
        scenario_hash = _hash_obj(
            {
                "portfolio_id": inventory.portfolio_id,
                "scenario_kind": scenario_kind,
                "affected_bucket": affected_bucket,
                "impact": impact,
            }
        )
        scenario = AccumulationScenario(
            scenario_id=f"scenario-{scenario_hash.removeprefix('sha256:')[:12]}",
            scenario_kind=scenario_kind,
            affected_portfolio_bucket=affected_bucket,
            potential_impact_bucket=impact,
            existing_controls=sorted(control_set.intersection(required_controls)),
            missing_controls=missing_controls,
            concentration_category=max_category,
            recommended_investigation=_scenario_investigation(scenario_kind),
            limitations=["scenario_is_source_free_not_probability_model"],
        )
        scenario.to_public_dict()
        scenarios.append(scenario)
    return scenarios


def compare_portfolios(
    *,
    baseline: PortfolioConcentrationSummary,
    current: PortfolioConcentrationSummary,
    comparison_kind: PortfolioComparisonKind,
) -> PortfolioComparison:
    """Compare two source-free portfolio states."""

    baseline_map = _finding_category_map(baseline)
    current_map = _finding_category_map(current)
    changed: list[str] = []
    increases: list[str] = []
    decreases: list[str] = []
    for key in sorted(set(baseline_map) | set(current_map)):
        previous = baseline_map.get(key, "none")
        now = current_map.get(key, "none")
        if previous == now:
            continue
        changed.append(key)
        if _category_rank(now) > _category_rank(previous):
            increases.append(key)
        else:
            decreases.append(key)
    comparison_hash = _hash_obj(
        {
            "baseline": baseline.portfolio_id,
            "current": current.portfolio_id,
            "kind": comparison_kind,
            "changed": changed,
        }
    )
    comparison = PortfolioComparison(
        comparison_id=f"portfolio-comparison-{comparison_hash.removeprefix('sha256:')[:12]}",
        comparison_kind=comparison_kind,
        baseline_portfolio_id=baseline.portfolio_id,
        current_portfolio_id=current.portfolio_id,
        changed_dimensions=changed,
        concentration_increases=increases,
        concentration_decreases=decreases,
        limitations=["comparison_uses_categories_and_ranges_only"],
    )
    comparison.to_public_dict()
    return comparison


def sign_portfolio_risk_record(
    *,
    inventory: UnderwritingPortfolioInventory,
    concentration: PortfolioConcentrationSummary,
    scenarios: Sequence[AccumulationScenario],
    comparison: PortfolioComparison | None = None,
) -> SignedPortfolioRiskRecord:
    """Generate a signed Portfolio Risk Record without capital-model claims."""

    scenario_hashes = [_hash_obj(scenario.to_public_dict()) for scenario in scenarios]
    comparison_hash = _hash_obj(comparison.to_public_dict()) if comparison else None
    record_subject = {
        "portfolio_id": inventory.portfolio_id,
        "inventory_hash": _hash_obj(inventory.to_public_dict()),
        "concentration_hash": _hash_obj(concentration.to_public_dict()),
        "scenario_hashes": scenario_hashes,
        "comparison_hash": comparison_hash,
    }
    record_hash = _hash_obj(record_subject)
    record = SignedPortfolioRiskRecord(
        record_id=f"portfolio-risk-record-{record_hash.removeprefix('sha256:')[:12]}",
        portfolio_id=inventory.portfolio_id,
        inventory_hash=cast("str", record_subject["inventory_hash"]),
        concentration_hash=cast("str", record_subject["concentration_hash"]),
        scenario_hashes=scenario_hashes,
        comparison_hash=comparison_hash,
        record_hash=record_hash,
        signature=_hash_obj({"record_hash": record_hash, "record": "portfolio-risk"}),
    )
    record.to_public_dict()
    return record


def verify_portfolio_risk_record(record: SignedPortfolioRiskRecord) -> bool:
    """Verify the fixture Portfolio Risk Record signature."""

    expected = _hash_obj({"record_hash": record.record_hash, "record": "portfolio-risk"})
    if expected != record.signature:
        return False
    if record.capital_model_claim or record.actuarial_model_claim:
        return False
    try:
        record.to_public_dict()
    except ValueError:
        return False
    return True


def _portfolio_dimensions(
    submission: AgentRiskSubmission,
    exposure: UnderwritingExposureProfile | None,
) -> dict[str, str]:
    dependencies = set(_string_list(submission.dependencies.get("dependency_categories", [])))
    external_actions = _string_list(
        submission.external_actions.get("external_action_categories", [])
    )
    return {
        "foundation_model_provider": _bucket_from_dependencies(dependencies, "foundation_model"),
        "model_family": str(submission.subject_agent.get("model_family", "unknown")),
        "cloud_provider": _bucket_from_dependencies(dependencies, "cloud_provider"),
        "identity_provider": _bucket_from_dependencies(dependencies, "identity_provider"),
        "mcp_server": "present" if "mcp_server" in dependencies else "absent",
        "agent_vendor": str(submission.subject_agent.get("agent_vendor_category", "unknown")),
        "critical_library": _bucket_from_dependencies(
            dependencies, "critical_open_source_dependency"
        ),
        "data_provider": _bucket_from_dependencies(dependencies, "data_provider"),
        "industry": str(submission.deployment_context.get("industry_bucket", "unknown")),
        "action_profile": "+".join(sorted(external_actions)) if external_actions else "unknown",
        "geography_bucket": str(submission.deployment_context.get("geography_bucket", "unknown")),
        "authority_category": str(
            submission.delegated_authority.get("authority_category", "unknown")
        ),
        "customer_impact_category": _customer_impact(submission, exposure),
    }


def _customer_impact(
    submission: AgentRiskSubmission,
    exposure: UnderwritingExposureProfile | None,
) -> str:
    if exposure is not None and exposure.customer_reach != "unknown":
        return exposure.customer_reach
    return str(submission.deployment_context.get("customer_reach", "unknown"))


def _bucket_from_dependencies(dependencies: set[str], category: str) -> str:
    return "present" if category in dependencies else "absent"


def _item_dimensions(item: dict[str, object]) -> Mapping[str, object]:
    dimensions = item.get("dimensions", {})
    if isinstance(dimensions, Mapping):
        return cast("Mapping[str, object]", dimensions)
    return {}


def _concentration_category(count: int, total: int) -> ConcentrationCategory:
    if total <= 0:
        return "insufficient_data"
    share = count / total
    if count == 0:
        return "none"
    if share >= 0.75 and count >= 3:
        return "critical"
    if share >= 0.50 and count >= 2:
        return "elevated"
    if share >= 0.34:
        return "moderate"
    return "low"


def _share_bucket(count: int, total: int) -> str:
    if total <= 0:
        return "unknown"
    share = count / total
    if share >= 0.75:
        return "75_to_100_percent"
    if share >= 0.50:
        return "50_to_75_percent"
    if share >= 0.25:
        return "25_to_50_percent"
    return "below_25_percent"


def _portfolio_status(categories: Sequence[ConcentrationCategory]) -> PortfolioStatus:
    if not categories:
        return "insufficient_data"
    if "critical" in categories:
        return "critical_concentration"
    if "elevated" in categories:
        return "elevated_concentration"
    if "moderate" in categories:
        return "moderate_concentration"
    return "diversified"


def _concentration_reason_codes(category: ConcentrationCategory) -> list[str]:
    if category in {"critical", "elevated", "moderate"}:
        return ["UNDERWRITING_PORTFOLIO_CONCENTRATION"]
    return ["UNDERWRITING_TECHNICAL_FACTS_ONLY"]


def _max_concentration_category(
    concentration: PortfolioConcentrationSummary,
) -> ConcentrationCategory:
    categories = [
        _category(str(finding.get("concentration_category", "none")))
        for finding in concentration.findings
    ]
    return cast(
        "ConcentrationCategory",
        max(categories, key=_category_rank, default="insufficient_data"),
    )


def _scenario_bucket(
    scenario_kind: AccumulationScenarioKind,
    concentration: PortfolioConcentrationSummary,
) -> str:
    preferred_dimension = {
        "shared_foundation_model_outage": "foundation_model_provider",
        "shared_model_regression": "model_family",
        "prompt_injection_campaign": "action_profile",
        "compromised_mcp_server": "mcp_server",
        "identity_provider_outage": "identity_provider",
        "cloud_region_outage": "cloud_provider",
        "tool_supply_chain_compromise": "action_profile",
        "critical_dependency_vulnerability": "critical_library",
        "multi_agent_coordination_failure": "authority_category",
        "vendor_signing_key_compromise": "agent_vendor",
        "shared_data_provider_corruption": "data_provider",
        "widespread_permission_expansion_bug": "authority_category",
    }[scenario_kind]
    candidates = [
        finding
        for finding in concentration.findings
        if finding.get("dimension") == preferred_dimension
    ]
    if not candidates:
        return "unknown"
    strongest = max(
        candidates,
        key=lambda finding: _category_rank(str(finding.get("concentration_category", "none"))),
    )
    return str(strongest.get("bucket", "unknown"))


def _scenario_required_controls(scenario_kind: AccumulationScenarioKind) -> list[str]:
    mapping = {
        "shared_foundation_model_outage": ["multi_provider_fallback", "incident_runbook"],
        "shared_model_regression": ["release_testing", "rollback_plan"],
        "prompt_injection_campaign": ["prompt_injection_tests", "data_access_controls"],
        "compromised_mcp_server": ["mcp_attestation", "tool_authorization"],
        "identity_provider_outage": ["break_glass_identity", "recovery_testing"],
        "cloud_region_outage": ["regional_resilience", "recovery_testing"],
        "tool_supply_chain_compromise": ["tool_sbom", "signature_verification"],
        "critical_dependency_vulnerability": ["dependency_monitoring", "remediation_slo"],
        "multi_agent_coordination_failure": ["delegation_limits", "human_approval"],
        "vendor_signing_key_compromise": ["key_rotation", "signature_verification"],
        "shared_data_provider_corruption": ["data_validation", "provider_fallback"],
        "widespread_permission_expansion_bug": ["authority_monitoring", "approval_gate"],
    }
    return mapping[scenario_kind]


def _scenario_impact(
    concentration_category: ConcentrationCategory,
    missing_controls: Sequence[str],
) -> Literal["low", "medium", "high", "critical", "unknown"]:
    if concentration_category == "insufficient_data":
        return "unknown"
    if concentration_category == "critical" and missing_controls:
        return "critical"
    if concentration_category in {"critical", "elevated"}:
        return "high"
    if concentration_category == "moderate":
        return "medium"
    return "low"


def _scenario_investigation(scenario_kind: AccumulationScenarioKind) -> str:
    return f"investigate_{scenario_kind}_controls"


def _finding_category_map(
    summary: PortfolioConcentrationSummary,
) -> dict[str, ConcentrationCategory]:
    result: dict[str, ConcentrationCategory] = {}
    for finding in summary.findings:
        key = f"{finding.get('dimension', 'unknown')}:{finding.get('bucket', 'unknown')}"
        result[key] = _category(str(finding.get("concentration_category", "none")))
    return result


def _category(value: str) -> ConcentrationCategory:
    if value in {"none", "low", "moderate", "elevated", "critical", "insufficient_data"}:
        return cast("ConcentrationCategory", value)
    return "insufficient_data"


def _category_rank(value: str | ConcentrationCategory) -> int:
    return {
        "none": 0,
        "low": 1,
        "moderate": 2,
        "elevated": 3,
        "critical": 4,
        "insufficient_data": -1,
    }.get(str(value), -1)


def _string_list(value: object) -> list[str]:
    if not isinstance(value, list):
        return []
    return [item for item in cast("list[object]", value) if isinstance(item, str)]


def _hash_obj(payload: object) -> str:
    data = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
    return f"sha256:{hashlib.sha256(data).hexdigest()}"
