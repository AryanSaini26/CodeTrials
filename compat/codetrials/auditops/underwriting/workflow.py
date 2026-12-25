"""Source-free underwriting-ready evidence exports."""

from __future__ import annotations

from pydantic import Field

from codetrials.auditops.models import SourceFreeAuditOpsModel
from codetrials.auditops.privacy import assert_auditops_public_artifact
from codetrials.exchange.common import hash_obj


class InsuranceBoundaryDocument(SourceFreeAuditOpsModel):
    """Explicit non-decisional insurance boundary."""

    boundary_id: str
    statements: list[str] = Field(default_factory=list)
    boundary_hash: str
    reason_codes: list[str] = Field(default_factory=list)

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="auditops-insurance-boundary.json")
        return payload


class AgentExposureProfile(SourceFreeAuditOpsModel):
    """Source-free agent exposure profile."""

    profile_id: str
    autonomy: str
    authority: str
    data_sensitivity: str
    tool_reach: str
    customer_reach: str
    financial_limit_category: str
    production_access: str
    third_party_dependency: str
    human_oversight: str
    incident_readiness: str
    control_testing_status: str
    profile_hash: str
    reason_codes: list[str] = Field(default_factory=list)

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="auditops-agent-exposure-profile.json")
        return payload


class ControlEffectivenessExport(SourceFreeAuditOpsModel):
    """Source-free control-effectiveness export."""

    export_id: str
    tested_control: str
    test_frequency: str
    latest_result: str
    evidence_freshness: str
    open_finding: bool
    exception_present: bool
    limitation_categories: list[str] = Field(default_factory=list)
    material_change: bool = False
    export_hash: str
    reason_codes: list[str] = Field(default_factory=list)

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="auditops-control-effectiveness.json")
        return payload


class IncidentNearMissExport(SourceFreeAuditOpsModel):
    """Source-free incident and near-miss export."""

    incident_id: str
    event_category: str
    impact_category: str
    near_miss: bool
    forensic_reference_hash: str
    loss_estimate_category: str | None = None
    loss_estimate_approved: bool = False
    export_hash: str
    reason_codes: list[str] = Field(default_factory=list)

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="auditops-incident-near-miss.json")
        return payload


class UnderwritingEvidencePackage(SourceFreeAuditOpsModel):
    """Signed source-free future-partner evidence package."""

    package_id: str
    package_category: str = "future_partner_technical_facts"
    insurance_boundary_hash: str
    exposure_profile_hash: str
    control_effectiveness_hashes: list[str] = Field(default_factory=list)
    incident_export_hashes: list[str] = Field(default_factory=list)
    technical_testing_record_hash: str | None = None
    package_hash: str
    package_signature: str
    decision_boundary: str = "technical facts only; no insurance decision"
    reason_codes: list[str] = Field(default_factory=list)

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="auditops-underwriting-package.json")
        return payload


def build_insurance_boundary_document() -> InsuranceBoundaryDocument:
    """Build the explicit insurance-boundary document."""

    statements = [
        "CodeTrials does not price risk.",
        "CodeTrials does not recommend premiums.",
        "CodeTrials does not bind coverage.",
        "CodeTrials does not determine insurance eligibility.",
        "CodeTrials exports verified technical facts and limitations.",
    ]
    boundary_hash = hash_obj({"statements": statements})
    document = InsuranceBoundaryDocument(
        boundary_id=f"insurance-boundary-{boundary_hash[:12]}",
        statements=statements,
        boundary_hash=boundary_hash,
        reason_codes=["AUDITOPS_INSURANCE_OVERCLAIM_REJECTED"],
    )
    document.to_public_dict()
    return document


def build_agent_exposure_profile(
    *,
    autonomy: str = "bounded",
    authority: str = "review_required",
    data_sensitivity: str = "source_free",
    tool_reach: str = "limited",
    customer_reach: str = "none",
    financial_limit_category: str = "none",
    production_access: str = "none",
    third_party_dependency: str = "declared",
    human_oversight: str = "required",
    incident_readiness: str = "documented",
    control_testing_status: str = "tested_current",
) -> AgentExposureProfile:
    """Build a source-free agent exposure profile."""

    body = {
        "autonomy": autonomy,
        "authority": authority,
        "data_sensitivity": data_sensitivity,
        "tool_reach": tool_reach,
        "customer_reach": customer_reach,
        "financial_limit_category": financial_limit_category,
        "production_access": production_access,
        "third_party_dependency": third_party_dependency,
        "human_oversight": human_oversight,
        "incident_readiness": incident_readiness,
        "control_testing_status": control_testing_status,
    }
    profile_hash = hash_obj(body)
    profile = AgentExposureProfile(
        profile_id=f"exposure-{profile_hash[:12]}",
        autonomy=autonomy,
        authority=authority,
        data_sensitivity=data_sensitivity,
        tool_reach=tool_reach,
        customer_reach=customer_reach,
        financial_limit_category=financial_limit_category,
        production_access=production_access,
        third_party_dependency=third_party_dependency,
        human_oversight=human_oversight,
        incident_readiness=incident_readiness,
        control_testing_status=control_testing_status,
        profile_hash=profile_hash,
        reason_codes=["AUDITOPS_AUTHORITY_BOUNDARY_ENFORCED"],
    )
    profile.to_public_dict()
    return profile


def build_control_effectiveness_export(
    *,
    tested_control: str,
    test_frequency: str = "quarterly_or_material_change",
    latest_result: str = "passed",
    evidence_freshness: str = "current",
    open_finding: bool = False,
    exception_present: bool = False,
    limitation_categories: list[str] | None = None,
    material_change: bool = False,
) -> ControlEffectivenessExport:
    """Build a source-free control-effectiveness export."""

    limitations = sorted(limitation_categories or [])
    body = {
        "tested_control": tested_control,
        "test_frequency": test_frequency,
        "latest_result": latest_result,
        "evidence_freshness": evidence_freshness,
        "open_finding": open_finding,
        "exception_present": exception_present,
        "limitation_categories": limitations,
        "material_change": material_change,
    }
    export_hash = hash_obj(body)
    export = ControlEffectivenessExport(
        export_id=f"control-effectiveness-{export_hash[:12]}",
        tested_control=tested_control,
        test_frequency=test_frequency,
        latest_result=latest_result,
        evidence_freshness=evidence_freshness,
        open_finding=open_finding,
        exception_present=exception_present,
        limitation_categories=limitations,
        material_change=material_change,
        export_hash=export_hash,
        reason_codes=["AUDITOPS_AUTHORITY_BOUNDARY_ENFORCED"],
    )
    export.to_public_dict()
    return export


def build_incident_near_miss_export(
    *,
    incident_id: str,
    event_category: str,
    impact_category: str,
    near_miss: bool,
    forensic_reference_hash: str,
    loss_estimate_category: str | None = None,
    loss_estimate_approved: bool = False,
) -> IncidentNearMissExport:
    """Build a source-free incident/near-miss export without unapproved loss estimates."""

    if loss_estimate_category and not loss_estimate_approved:
        raise ValueError("loss estimate category requires explicit approval")
    body = {
        "incident_id": incident_id,
        "event_category": event_category,
        "impact_category": impact_category,
        "near_miss": near_miss,
        "forensic_reference_hash": forensic_reference_hash,
        "loss_estimate_category": loss_estimate_category,
        "loss_estimate_approved": loss_estimate_approved,
    }
    export_hash = hash_obj(body)
    export = IncidentNearMissExport(
        incident_id=incident_id,
        event_category=event_category,
        impact_category=impact_category,
        near_miss=near_miss,
        forensic_reference_hash=forensic_reference_hash,
        loss_estimate_category=loss_estimate_category,
        loss_estimate_approved=loss_estimate_approved,
        export_hash=export_hash,
        reason_codes=["AUDITOPS_AUTHORITY_BOUNDARY_ENFORCED"],
    )
    export.to_public_dict()
    return export


def build_underwriting_evidence_package(
    *,
    boundary: InsuranceBoundaryDocument,
    exposure_profile: AgentExposureProfile,
    controls: list[ControlEffectivenessExport],
    incidents: list[IncidentNearMissExport] | None = None,
    technical_testing_record_hash: str | None = None,
    signer_ref: str = "underwriting-export-signer-fixture",
) -> UnderwritingEvidencePackage:
    """Build a signed technical-facts-only underwriting evidence package."""

    control_hashes = sorted(control.export_hash for control in controls)
    incident_hashes = sorted(incident.export_hash for incident in incidents or [])
    body = {
        "insurance_boundary_hash": boundary.boundary_hash,
        "exposure_profile_hash": exposure_profile.profile_hash,
        "control_effectiveness_hashes": control_hashes,
        "incident_export_hashes": incident_hashes,
        "technical_testing_record_hash": technical_testing_record_hash,
    }
    package_hash = hash_obj(body)
    signature = hash_obj({"package_hash": package_hash, "signer_ref": signer_ref})
    package = UnderwritingEvidencePackage(
        package_id=f"underwriting-package-{package_hash[:12]}",
        insurance_boundary_hash=boundary.boundary_hash,
        exposure_profile_hash=exposure_profile.profile_hash,
        control_effectiveness_hashes=control_hashes,
        incident_export_hashes=incident_hashes,
        technical_testing_record_hash=technical_testing_record_hash,
        package_hash=package_hash,
        package_signature=signature,
        reason_codes=["AUDITOPS_INSURANCE_OVERCLAIM_REJECTED"],
    )
    package.to_public_dict()
    return package


def verify_underwriting_evidence_package(
    package: UnderwritingEvidencePackage | dict[str, object],
    *,
    signer_ref: str = "underwriting-export-signer-fixture",
) -> bool:
    """Verify a source-free underwriting evidence package signature."""

    current = (
        package
        if isinstance(package, UnderwritingEvidencePackage)
        else UnderwritingEvidencePackage.model_validate(package)
    )
    body = {
        "insurance_boundary_hash": current.insurance_boundary_hash,
        "exposure_profile_hash": current.exposure_profile_hash,
        "control_effectiveness_hashes": current.control_effectiveness_hashes,
        "incident_export_hashes": current.incident_export_hashes,
        "technical_testing_record_hash": current.technical_testing_record_hash,
    }
    package_hash = hash_obj(body)
    signature = hash_obj({"package_hash": package_hash, "signer_ref": signer_ref})
    return current.package_hash == package_hash and current.package_signature == signature
