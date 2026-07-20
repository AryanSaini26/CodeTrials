"""Consent-based Agent Risk Data Network primitives for v4.7 underwriting."""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from collections.abc import Mapping, Sequence
from typing import Literal, cast

from pydantic import BaseModel, ConfigDict, Field

from codetrials.underwriting.models import SourceFreeUnderwritingModel
from codetrials.underwriting.privacy import (
    assert_underwriting_public_artifact,
    find_raw_underwriting_keys,
)

ContributionSourceCategory = Literal[
    "submission",
    "exposure",
    "incident",
    "testing",
    "dependency",
    "covenant",
    "portfolio",
    "renewal",
]

ContributionProvenance = Literal["observed", "synthetic", "fixture"]

AggregateReportKind = Literal[
    "exposure_distribution",
    "common_control_gaps",
    "testing_result_distribution",
    "incident_near_miss_categories",
    "dependency_concentration",
    "remediation_duration_buckets",
    "covenant_breach_categories",
]


class ContributionConsent(SourceFreeUnderwritingModel):
    """Consent contract for source-free risk-data contribution."""

    consent_id: str
    consent_version: str
    contributor_id: str
    artifact_categories: list[str]
    time_period: str
    permitted_uses: list[str]
    retention: str
    withdrawal: str
    aggregate_report_eligibility: bool
    research_eligibility: bool
    commercial_product_eligibility: bool
    prohibited_uses: list[str]
    reason_codes: list[str] = Field(default_factory=lambda: ["UNDERWRITING_CONSENT_MISSING"])

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(
            payload,
            source="underwriting-contribution-consent.json",
        )
        return payload


class ContributionPreview(SourceFreeUnderwritingModel):
    """Exact source-free preview of fields eligible to leave a participant environment."""

    preview_id: str
    consent_id: str
    included_fields: list[str]
    excluded_fields: list[str]
    artifact_categories: list[str]
    eligible: bool
    reason_codes: list[str]

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(
            payload,
            source="underwriting-contribution-preview.json",
        )
        return payload


class DeidentificationResult(SourceFreeUnderwritingModel):
    """Source-free deidentification output."""

    transformation_version: str
    payload: dict[str, object]
    direct_identifier_removed_count: int
    stable_identifier_transformed_count: int
    rare_category_suppressed_count: int
    exact_date_bucketed_count: int
    exact_financial_value_bucketed_count: int
    small_geography_suppressed_count: int
    small_cohort_attribute_suppressed_count: int
    reason_codes: list[str] = Field(default_factory=lambda: ["UNDERWRITING_TECHNICAL_FACTS_ONLY"])

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(payload, source="underwriting-deidentified-result.json")
        return payload


class CohortPrivacyPolicy(BaseModel):
    """Configurable cohort privacy thresholds."""

    model_config = ConfigDict(extra="forbid")

    minimum_cohort_size: int = 5
    suppress_rare_event_threshold: int = 2
    suppress_small_cell_threshold: int = 3
    no_single_participant_reports: bool = True


class CohortPrivacyResult(SourceFreeUnderwritingModel):
    """Cohort privacy threshold result."""

    status: Literal["available", "unavailable"]
    participant_count: int
    suppressed_cells: list[str]
    unavailable_reason: str | None
    selection_bias_warning: str
    reason_codes: list[str]

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(payload, source="underwriting-cohort-privacy.json")
        return payload


class SignedContribution(SourceFreeUnderwritingModel):
    """Signed source-free data-network contribution."""

    contribution_id: str
    consent_version: str
    transformation_version: str
    source_category: ContributionSourceCategory
    provenance: ContributionProvenance
    payload_hash: str
    contributor_signature: str
    ingestion_verification: Literal["verified", "failed"]
    withdrawal_status: Literal["active", "withdrawn"]
    record_hash: str
    signature_algorithm: Literal["fixture-sha256"] = "fixture-sha256"
    signature: str
    reason_codes: list[str] = Field(default_factory=lambda: ["UNDERWRITING_TECHNICAL_FACTS_ONLY"])

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(payload, source="underwriting-signed-contribution.json")
        return payload


class ContributionWithdrawalRecord(SourceFreeUnderwritingModel):
    """Withdrawal/deletion record for data-network contributions."""

    withdrawal_id: str
    contribution_id: str
    delete_categories: list[str]
    exclude_from_future_aggregates: bool
    cannot_reconstruct_after_publication: list[str]
    withdrawal_status: Literal["recorded", "already_withdrawn"]
    reason_codes: list[str] = Field(default_factory=lambda: ["UNDERWRITING_CONSENT_MISSING"])

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(
            payload, source="underwriting-contribution-withdrawal.json"
        )
        return payload


class AggregateBenchmarkReport(SourceFreeUnderwritingModel):
    """Aggregate benchmark report with cohort privacy disclosures."""

    report_id: str
    report_kind: AggregateReportKind
    status: Literal["available", "unavailable"]
    sample_size: int
    participant_count: int
    coverage_dates: str
    data_provenance: list[str]
    suppression_rules: list[str]
    selection_bias_warning: str
    missing_data_limitations: list[str]
    cells: list[dict[str, object]]
    independent_validity_established: bool = False
    reason_codes: list[str] = Field(default_factory=lambda: ["UNDERWRITING_TECHNICAL_FACTS_ONLY"])

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(payload, source="underwriting-aggregate-report.json")
        return payload


def build_contribution_consent(**overrides: object) -> ContributionConsent:
    """Build a deterministic source-free contribution consent."""

    base: dict[str, object] = {
        "consent_id": "consent-anon-001",
        "consent_version": "4.7-consent-v1",
        "contributor_id": "contributor-bucket-001",
        "artifact_categories": ["exposure", "testing", "incident", "covenant"],
        "time_period": "current_quarter",
        "permitted_uses": ["aggregate_benchmark", "risk_research"],
        "retention": "retain_source_free_contribution_until_withdrawal",
        "withdrawal": "exclude_future_aggregates_after_withdrawal",
        "aggregate_report_eligibility": True,
        "research_eligibility": True,
        "commercial_product_eligibility": False,
        "prohibited_uses": [
            "single_participant_report",
            "raw_artifact_reconstruction",
            "regulated_insurance_decision",
        ],
    }
    base.update(overrides)
    consent = ContributionConsent.model_validate(base)
    consent.to_public_dict()
    return consent


def build_contribution_preview(
    *,
    consent: ContributionConsent,
    payload: Mapping[str, object],
) -> ContributionPreview:
    """Show exactly which source-free fields would leave the participant environment."""

    if find_raw_underwriting_keys(payload):
        raise ValueError("contribution preview: raw underwriting/private keys rejected")
    included: list[str] = []
    excluded: list[str] = []
    for key in sorted(payload):
        if key in _allowed_contribution_fields() and key in consent.artifact_categories:
            included.append(key)
        else:
            excluded.append(key)
    preview_hash = _hash_obj({"consent": consent.consent_id, "included": included})
    preview = ContributionPreview(
        preview_id=f"contribution-preview-{preview_hash.removeprefix('sha256:')[:12]}",
        consent_id=consent.consent_id,
        included_fields=included,
        excluded_fields=excluded,
        artifact_categories=consent.artifact_categories,
        eligible=bool(included) and consent.aggregate_report_eligibility,
        reason_codes=["UNDERWRITING_TECHNICAL_FACTS_ONLY"]
        if included
        else ["UNDERWRITING_EVIDENCE_MISSING"],
    )
    preview.to_public_dict()
    return preview


def deidentify_contribution(
    payload: Mapping[str, object],
    *,
    rare_categories: Sequence[str] = (),
    small_geography_buckets: Sequence[str] = (),
    small_cohort_attributes: Sequence[str] = (),
    transformation_version: str = "deidentify-v1",
) -> DeidentificationResult:
    """Remove or transform identifiers, rare categories, exact dates, and exact values."""

    output: dict[str, object] = {}
    counters = Counter[str]()
    rare = set(rare_categories)
    small_geo = set(small_geography_buckets)
    small_cohort = set(small_cohort_attributes)
    for key, value in payload.items():
        normalized = key.lower()
        if normalized in {"name", "email_address", "company", "organization"}:
            counters["direct"] += 1
            continue
        if normalized.endswith("_id") or normalized.endswith("_hash"):
            output[key] = _hash_obj({"stable": str(value)})[:24]
            counters["stable"] += 1
        elif normalized.endswith("_date") or normalized.endswith("_timestamp"):
            output[key] = "date_bucket"
            counters["date"] += 1
        elif normalized.endswith("_amount") or normalized.endswith("_value"):
            output[key] = _financial_bucket(value)
            counters["financial"] += 1
        elif isinstance(value, str) and value in rare:
            output[key] = "suppressed_rare_category"
            counters["rare"] += 1
        elif isinstance(value, str) and value in small_geo:
            output[key] = "suppressed_small_geography"
            counters["geo"] += 1
        elif isinstance(value, str) and value in small_cohort:
            output[key] = "suppressed_small_cohort"
            counters["cohort"] += 1
        else:
            output[key] = _safe_value(value)
    result = DeidentificationResult(
        transformation_version=transformation_version,
        payload=output,
        direct_identifier_removed_count=counters["direct"],
        stable_identifier_transformed_count=counters["stable"],
        rare_category_suppressed_count=counters["rare"],
        exact_date_bucketed_count=counters["date"],
        exact_financial_value_bucketed_count=counters["financial"],
        small_geography_suppressed_count=counters["geo"],
        small_cohort_attribute_suppressed_count=counters["cohort"],
    )
    result.to_public_dict()
    return result


def evaluate_cohort_privacy(
    *,
    participant_count: int,
    cell_counts: Mapping[str, int],
    policy: CohortPrivacyPolicy | None = None,
) -> CohortPrivacyResult:
    """Apply cohort thresholds with unavailable status for unsafe aggregates."""

    policy = policy or CohortPrivacyPolicy()
    suppressed = sorted(
        cell
        for cell, count in cell_counts.items()
        if count < policy.suppress_small_cell_threshold
        or count < policy.suppress_rare_event_threshold
    )
    unavailable_reason = None
    if participant_count < policy.minimum_cohort_size:
        unavailable_reason = "minimum_cohort_size_not_met"
    if policy.no_single_participant_reports and participant_count <= 1:
        unavailable_reason = "single_participant_report_prohibited"
    status = "unavailable" if unavailable_reason else "available"
    result = CohortPrivacyResult(
        status=status,
        participant_count=participant_count,
        suppressed_cells=suppressed,
        unavailable_reason=unavailable_reason,
        selection_bias_warning="voluntary_contribution_selection_bias_possible",
        reason_codes=["UNDERWRITING_CONSENT_MISSING"]
        if status == "unavailable"
        else ["UNDERWRITING_TECHNICAL_FACTS_ONLY"],
    )
    result.to_public_dict()
    return result


def sign_contribution(
    *,
    consent: ContributionConsent,
    deidentified: DeidentificationResult,
    source_category: ContributionSourceCategory,
    provenance: ContributionProvenance,
    contributor_signature: str | None = None,
    withdrawal_status: Literal["active", "withdrawn"] = "active",
) -> SignedContribution:
    """Sign a source-free contribution with provenance and withdrawal status."""

    payload_hash = _hash_obj(deidentified.to_public_dict())
    contributor_sig = contributor_signature or _hash_obj(
        {"contributor": consent.contributor_id, "payload_hash": payload_hash}
    )
    record_hash = _hash_obj(
        {
            "consent_version": consent.consent_version,
            "transformation_version": deidentified.transformation_version,
            "source_category": source_category,
            "provenance": provenance,
            "payload_hash": payload_hash,
            "withdrawal_status": withdrawal_status,
        }
    )
    contribution = SignedContribution(
        contribution_id=f"contribution-{record_hash.removeprefix('sha256:')[:12]}",
        consent_version=consent.consent_version,
        transformation_version=deidentified.transformation_version,
        source_category=source_category,
        provenance=provenance,
        payload_hash=payload_hash,
        contributor_signature=contributor_sig,
        ingestion_verification="verified" if withdrawal_status == "active" else "failed",
        withdrawal_status=withdrawal_status,
        record_hash=record_hash,
        signature=_hash_obj({"record_hash": record_hash, "contribution": "risk-data-network"}),
    )
    contribution.to_public_dict()
    return contribution


def verify_contribution(contribution: SignedContribution) -> bool:
    """Verify a fixture contribution signature."""

    expected = _hash_obj(
        {"record_hash": contribution.record_hash, "contribution": "risk-data-network"}
    )
    if expected != contribution.signature:
        return False
    try:
        contribution.to_public_dict()
    except ValueError:
        return False
    return True


def withdraw_contribution(contribution: SignedContribution) -> ContributionWithdrawalRecord:
    """Record withdrawal and deletion/exclusion boundaries."""

    withdrawal_hash = _hash_obj({"contribution_id": contribution.contribution_id})
    record = ContributionWithdrawalRecord(
        withdrawal_id=f"withdrawal-{withdrawal_hash.removeprefix('sha256:')[:12]}",
        contribution_id=contribution.contribution_id,
        delete_categories=["local_source_free_contribution"],
        exclude_from_future_aggregates=True,
        cannot_reconstruct_after_publication=["already_published_aggregate_cells"],
        withdrawal_status="already_withdrawn"
        if contribution.withdrawal_status == "withdrawn"
        else "recorded",
    )
    record.to_public_dict()
    return record


def generate_aggregate_benchmark_report(
    *,
    report_kind: AggregateReportKind,
    contributions: Sequence[SignedContribution],
    cell_counts: Mapping[str, int],
    participant_count: int,
    coverage_dates: str = "date_bucket",
    policy: CohortPrivacyPolicy | None = None,
    independent_validity_established: bool = False,
) -> AggregateBenchmarkReport:
    """Generate a cohort-safe aggregate benchmark report."""

    privacy = evaluate_cohort_privacy(
        participant_count=participant_count,
        cell_counts=cell_counts,
        policy=policy,
    )
    suppressed = set(privacy.suppressed_cells)
    cells: list[dict[str, object]] = [
        {"cell": cell, "count": count}
        for cell, count in sorted(cell_counts.items())
        if cell not in suppressed and privacy.status == "available"
    ]
    report_hash = _hash_obj(
        {
            "report_kind": report_kind,
            "contribution_count": len(contributions),
            "participant_count": participant_count,
            "cells": cells,
        }
    )
    report = AggregateBenchmarkReport(
        report_id=f"aggregate-report-{report_hash.removeprefix('sha256:')[:12]}",
        report_kind=report_kind,
        status=privacy.status,
        sample_size=len(contributions),
        participant_count=participant_count,
        coverage_dates=coverage_dates,
        data_provenance=sorted({contribution.provenance for contribution in contributions}),
        suppression_rules=[
            "minimum_cohort_size",
            "no_single_participant_reports",
            "rare_event_suppression",
            "small_cell_suppression",
        ],
        selection_bias_warning=privacy.selection_bias_warning,
        missing_data_limitations=["voluntary_contribution_missing_data_possible"],
        cells=cells,
        independent_validity_established=independent_validity_established,
        reason_codes=privacy.reason_codes,
    )
    report.to_public_dict()
    return report


def _allowed_contribution_fields() -> set[str]:
    return {
        "submission",
        "exposure",
        "incident",
        "testing",
        "dependency",
        "covenant",
        "portfolio",
        "renewal",
    }


def _financial_bucket(value: object) -> str:
    if not isinstance(value, (int, float)):
        return "financial_value_bucket_unknown"
    if value <= 0:
        return "financial_value_bucket_zero"
    if value < 10_000:
        return "financial_value_bucket_low"
    if value < 100_000:
        return "financial_value_bucket_medium"
    return "financial_value_bucket_high"


def _safe_value(value: object) -> object:
    if isinstance(value, str):
        lowered = value.lower()
        if "@" in value or "http://" in lowered or "https://" in lowered:
            return "suppressed_private_identifier"
        return value
    if isinstance(value, (int, float, bool)) or value is None:
        return value
    if isinstance(value, list):
        return [str(item) for item in cast("list[object]", value)]
    if isinstance(value, Mapping):
        return {
            str(key): _safe_value(item)
            for key, item in cast("Mapping[object, object]", value).items()
        }
    return str(value)


def _hash_obj(payload: object) -> str:
    data = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
    return f"sha256:{hashlib.sha256(data).hexdigest()}"
