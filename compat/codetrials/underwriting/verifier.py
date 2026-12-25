"""Offline verifier dispatch for v4.7 underwriting artifacts."""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

from pydantic import Field

from codetrials.underwriting.appetite import (
    SignedUnderwritingEvidenceRecord,
    verify_underwriting_evidence_record,
)
from codetrials.underwriting.covenants import CovenantChangeReceipt, verify_covenant_change_receipt
from codetrials.underwriting.data_network import SignedContribution, verify_contribution
from codetrials.underwriting.evidence_graph import (
    UnderwritingEvidencePackage,
    verify_underwriting_evidence_package,
)
from codetrials.underwriting.exposure import SignedExposureRecord, verify_exposure_record
from codetrials.underwriting.incidents import (
    SignedIncidentHistoryProfile,
    verify_incident_history_profile,
)
from codetrials.underwriting.models import SourceFreeUnderwritingModel
from codetrials.underwriting.portfolio import (
    SignedPortfolioRiskRecord,
    verify_portfolio_risk_record,
)
from codetrials.underwriting.privacy import assert_underwriting_public_artifact
from codetrials.underwriting.renewal import ClaimsEvidencePackage, verify_claims_evidence_package


class UnderwritingVerifierResult(SourceFreeUnderwritingModel):
    """Source-free offline verifier result."""

    ok: bool
    artifact_type: str
    summary: str
    details: list[str]
    reason_codes: list[str] = Field(default_factory=lambda: ["UNDERWRITING_TECHNICAL_FACTS_ONLY"])

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(payload, source="underwriting-verifier-result.json")
        return payload


def verify_underwriting_artifact(path: Path) -> UnderwritingVerifierResult:
    """Verify a source-free v4.7 underwriting artifact offline."""

    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return _result(
            ok=False,
            artifact_type="codetrials-underwriting-unknown",
            summary="Underwriting artifact FAILED",
            details=[f"could not load JSON: {type(exc).__name__}"],
        )
    if not isinstance(payload, dict):
        return _result(
            ok=False,
            artifact_type="codetrials-underwriting-unknown",
            summary="Underwriting artifact FAILED",
            details=["artifact payload is not an object"],
        )
    data = cast("dict[str, object]", payload)
    try:
        assert_underwriting_public_artifact(data, source=str(path.name))
    except ValueError:
        return _result(
            ok=False,
            artifact_type="codetrials-underwriting-private-or-regulated",
            summary="Underwriting artifact FAILED privacy boundary",
            details=["artifact contains private data or regulated-activity overclaim"],
        )
    verified = _verify_payload(data)
    if verified is not None:
        return verified
    return _result(
        ok=False,
        artifact_type="codetrials-underwriting-unknown",
        summary="Underwriting artifact type not recognized",
        details=["recognized source-free JSON, but no v4.7 verifier matched"],
    )


def _verify_payload(data: dict[str, object]) -> UnderwritingVerifierResult | None:
    if "evidence_package_hash" in data and "appetite_version" in data:
        record = SignedUnderwritingEvidenceRecord.model_validate(data)
        ok = verify_underwriting_evidence_record(record)
        return _artifact_result(ok, "codetrials-underwriting-evidence-record")
    if "manifest_hash" in data and "evidence_graph" in data:
        package = UnderwritingEvidencePackage.model_validate(data)
        ok = verify_underwriting_evidence_package(package)
        return _artifact_result(ok, "codetrials-underwriting-evidence-package")
    if "exposure_profile_id" in data and "scope_hash" in data:
        exposure = SignedExposureRecord.model_validate(data)
        ok = verify_exposure_record(exposure)
        return _artifact_result(ok, "codetrials-underwriting-exposure-record")
    if "taxonomy_version" in data and "incident_count" in data:
        profile = SignedIncidentHistoryProfile.model_validate(data)
        ok = verify_incident_history_profile(profile)
        return _artifact_result(ok, "codetrials-underwriting-incident-history-profile")
    if "portfolio_id" in data and "concentration_hash" in data:
        portfolio = SignedPortfolioRiskRecord.model_validate(data)
        ok = verify_portfolio_risk_record(portfolio)
        return _artifact_result(ok, "codetrials-underwriting-portfolio-risk-record")
    if "condition_id" in data and "receipt_hash" in data:
        receipt = CovenantChangeReceipt.model_validate(data)
        ok = verify_covenant_change_receipt(receipt)
        return _artifact_result(ok, "codetrials-underwriting-covenant-change-receipt")
    if "package_hash" in data and "chain_of_custody_hash" in data:
        claims = ClaimsEvidencePackage.model_validate(data)
        ok = verify_claims_evidence_package(claims)
        return _artifact_result(ok, "codetrials-underwriting-claims-evidence-package")
    if "contribution_id" in data and "payload_hash" in data:
        contribution = SignedContribution.model_validate(data)
        ok = verify_contribution(contribution)
        return _artifact_result(ok, "codetrials-underwriting-data-contribution")
    return None


def _artifact_result(ok: bool, artifact_type: str) -> UnderwritingVerifierResult:
    return _result(
        ok=ok,
        artifact_type=artifact_type,
        summary=f"{artifact_type} {'VERIFIED' if ok else 'FAILED'}",
        details=["source-free offline verifier; no server, secret, or private workspace required"],
    )


def _result(
    *,
    ok: bool,
    artifact_type: str,
    summary: str,
    details: list[str],
) -> UnderwritingVerifierResult:
    result = UnderwritingVerifierResult(
        ok=ok,
        artifact_type=artifact_type,
        summary=summary,
        details=details,
        reason_codes=["UNDERWRITING_TECHNICAL_FACTS_ONLY"]
        if ok
        else ["UNDERWRITING_EVIDENCE_MISSING"],
    )
    result.to_public_dict()
    return result


__all__ = ["UnderwritingVerifierResult", "verify_underwriting_artifact"]
