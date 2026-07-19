"""Source-free signed Technical Testing Records."""

from __future__ import annotations

from typing import Any, cast

from pydantic import Field

from codetrials.auditops.models import SourceFreeAuditOpsModel
from codetrials.auditops.privacy import assert_auditops_public_artifact
from codetrials.exchange.common import hash_obj

RECORD_ARTIFACT_TYPE = "codetrials-auditops-technical-testing-record"


class TechnicalTestingRecord(SourceFreeAuditOpsModel):
    """Source-free Technical Testing Record binding one AuditOps cycle."""

    artifact_type: str = RECORD_ARTIFACT_TYPE
    record_id: str
    engagement_id: str
    subject_category: str
    scope_hash: str
    framework_versions: list[str] = Field(default_factory=list)
    test_plan_hash: str
    environment_hash: str
    result_hash: str
    evidence_sample_hashes: list[str] = Field(default_factory=list)
    finding_hashes: list[str] = Field(default_factory=list)
    exception_hashes: list[str] = Field(default_factory=list)
    remediation_hashes: list[str] = Field(default_factory=list)
    retest_hashes: list[str] = Field(default_factory=list)
    reviewer_action_hashes: list[str] = Field(default_factory=list)
    limitation_categories: list[str] = Field(default_factory=list)
    validity_start: str
    validity_end: str
    supersedes_record_id: str | None = None
    record_hash: str
    record_signature: str | None = None
    signature_status: str = "unsigned"
    reason_codes: list[str] = Field(default_factory=list)

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="auditops-technical-testing-record.json")
        return payload


class BuyerTestingSummary(SourceFreeAuditOpsModel):
    """Buyer-facing source-free testing summary."""

    summary_id: str
    record_id: str
    current_status: str
    tested_control_count: int
    open_finding_count: int
    exception_count: int
    limitation_categories: list[str] = Field(default_factory=list)
    verification_instruction: str = "verify offline with codetrials-verify"
    summary_hash: str
    reason_codes: list[str] = Field(default_factory=list)

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="auditops-buyer-testing-summary.json")
        return payload


class TrustPublicationProjection(SourceFreeAuditOpsModel):
    """Source-free TrustOps/Trust Center publication projection."""

    projection_id: str
    record_id: str
    trustops_update_count: int
    trust_center_status: str
    answer_status: str
    publication_hash: str
    reason_codes: list[str] = Field(default_factory=list)

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="auditops-trust-publication.json")
        return payload


def build_technical_testing_record(
    *,
    engagement_id: str,
    subject_category: str,
    scope_hash: str,
    framework_versions: list[str],
    test_plan: dict[str, object],
    execution_run: dict[str, object],
    evidence_samples: list[dict[str, object]] | None = None,
    findings: list[dict[str, object]] | None = None,
    exceptions: list[dict[str, object]] | None = None,
    remediations: list[dict[str, object]] | None = None,
    retests: list[dict[str, object]] | None = None,
    reviewer_actions: list[dict[str, object]] | None = None,
    validity_start: str,
    validity_end: str,
    supersedes_record_id: str | None = None,
) -> TechnicalTestingRecord:
    """Bind source-free AuditOps artifacts into a Technical Testing Record."""

    environment_hash = hash_obj(_pick(execution_run, ["mode", "provenance"]))
    limitation_categories = sorted(
        set(_string_list(_nested(execution_run, "provenance", "limitations")))
    )
    test_plan_hash = str(test_plan.get("plan_hash", ""))
    result_hash = str(execution_run.get("result_hash", ""))
    evidence_sample_hashes = _hashes(evidence_samples or [], "sample_hash")
    finding_hashes = _hashes(findings or [], "finding_hash")
    exception_hashes = _hashes(exceptions or [], "exception_hash")
    remediation_hashes = _hashes(remediations or [], "remediation_hash")
    retest_hashes = _hashes(retests or [], "retest_hash")
    reviewer_action_hashes = _hashes(reviewer_actions or [], "action_hash")
    body = {
        "engagement_id": engagement_id,
        "subject_category": subject_category,
        "scope_hash": scope_hash,
        "framework_versions": sorted(framework_versions),
        "test_plan_hash": test_plan_hash,
        "environment_hash": environment_hash,
        "result_hash": result_hash,
        "evidence_sample_hashes": evidence_sample_hashes,
        "finding_hashes": finding_hashes,
        "exception_hashes": exception_hashes,
        "remediation_hashes": remediation_hashes,
        "retest_hashes": retest_hashes,
        "reviewer_action_hashes": reviewer_action_hashes,
        "validity_start": validity_start,
        "validity_end": validity_end,
        "supersedes_record_id": supersedes_record_id,
    }
    record_hash = hash_obj(body)
    record = TechnicalTestingRecord(
        record_id=f"ttr-{record_hash[:12]}",
        engagement_id=engagement_id,
        subject_category=subject_category,
        scope_hash=scope_hash,
        framework_versions=sorted(framework_versions),
        test_plan_hash=test_plan_hash,
        environment_hash=environment_hash,
        result_hash=result_hash,
        evidence_sample_hashes=evidence_sample_hashes,
        finding_hashes=finding_hashes,
        exception_hashes=exception_hashes,
        remediation_hashes=remediation_hashes,
        retest_hashes=retest_hashes,
        reviewer_action_hashes=reviewer_action_hashes,
        limitation_categories=limitation_categories,
        validity_start=validity_start,
        validity_end=validity_end,
        supersedes_record_id=supersedes_record_id,
        record_hash=record_hash,
        reason_codes=["AUDITOPS_RECORD_UNSIGNED"],
    )
    record.to_public_dict()
    return record


def sign_technical_testing_record(
    record: TechnicalTestingRecord | dict[str, object],
    *,
    signer_ref: str = "auditops-signer-fixture",
) -> TechnicalTestingRecord:
    """Sign a Technical Testing Record with a deterministic source-free signature."""

    current = _record(record)
    signature = _signature(current, signer_ref=signer_ref)
    signed = current.model_copy(
        update={
            "record_signature": signature,
            "signature_status": "signed",
            "reason_codes": ["AUDITOPS_AUTHORITY_BOUNDARY_ENFORCED"],
        }
    )
    signed.to_public_dict()
    return signed


def verify_technical_testing_record(record: TechnicalTestingRecord | dict[str, object]) -> bool:
    """Verify record hash and deterministic signature."""

    current = _record(record)
    if not current.record_signature:
        return False
    return current.record_hash == _record_hash(current) and current.record_signature == _signature(
        current, signer_ref="auditops-signer-fixture"
    )


def explain_technical_testing_record(
    record: TechnicalTestingRecord | dict[str, object],
) -> dict[str, object]:
    """Return a source-free explanation of record coverage and verification."""

    current = _record(record)
    payload: dict[str, object] = {
        "schema_version": "4.6",
        "artifact_type": RECORD_ARTIFACT_TYPE,
        "record_id": current.record_id,
        "signature_verified": verify_technical_testing_record(current),
        "tested_control_count": len(current.framework_versions),
        "finding_count": len(current.finding_hashes),
        "exception_count": len(current.exception_hashes),
        "remediation_count": len(current.remediation_hashes),
        "retest_count": len(current.retest_hashes),
        "supersedes_record_id": current.supersedes_record_id,
        "privacy": "source-free explanation; no source, names, private evidence, or secrets",
    }
    assert_auditops_public_artifact(payload, source="auditops-record-explain.json")
    return payload


def build_buyer_testing_summary(
    record: TechnicalTestingRecord | dict[str, object],
) -> BuyerTestingSummary:
    """Build a source-free buyer-facing testing summary."""

    current = _record(record)
    body = {
        "record_id": current.record_id,
        "signature_status": current.signature_status,
        "findings": len(current.finding_hashes),
        "exceptions": len(current.exception_hashes),
        "limitations": current.limitation_categories,
    }
    summary_hash = hash_obj(body)
    summary = BuyerTestingSummary(
        summary_id=f"buyer-summary-{summary_hash[:12]}",
        record_id=current.record_id,
        current_status="verified" if verify_technical_testing_record(current) else "unverified",
        tested_control_count=len(current.framework_versions),
        open_finding_count=len(current.finding_hashes),
        exception_count=len(current.exception_hashes),
        limitation_categories=current.limitation_categories,
        summary_hash=summary_hash,
        reason_codes=["AUDITOPS_AUTHORITY_BOUNDARY_ENFORCED"],
    )
    summary.to_public_dict()
    return summary


def build_trust_publication_projection(
    record: TechnicalTestingRecord | dict[str, object],
) -> TrustPublicationProjection:
    """Project source-free TrustOps and Trust Center updates from a record."""

    current = _record(record)
    verified = verify_technical_testing_record(current)
    body = {
        "record_id": current.record_id,
        "verified": verified,
        "finding_count": len(current.finding_hashes),
        "exception_count": len(current.exception_hashes),
    }
    publication_hash = hash_obj(body)
    projection = TrustPublicationProjection(
        projection_id=f"trust-pub-{publication_hash[:12]}",
        record_id=current.record_id,
        trustops_update_count=len(current.framework_versions),
        trust_center_status="ready_to_publish" if verified else "hold_unverified",
        answer_status="testing_record_available" if verified else "signature_required",
        publication_hash=publication_hash,
        reason_codes=["AUDITOPS_AUTHORITY_BOUNDARY_ENFORCED"],
    )
    projection.to_public_dict()
    return projection


def _record(record: TechnicalTestingRecord | dict[str, object]) -> TechnicalTestingRecord:
    return (
        record
        if isinstance(record, TechnicalTestingRecord)
        else TechnicalTestingRecord.model_validate(record)
    )


def _record_hash(record: TechnicalTestingRecord) -> str:
    body = {
        "engagement_id": record.engagement_id,
        "subject_category": record.subject_category,
        "scope_hash": record.scope_hash,
        "framework_versions": record.framework_versions,
        "test_plan_hash": record.test_plan_hash,
        "environment_hash": record.environment_hash,
        "result_hash": record.result_hash,
        "evidence_sample_hashes": record.evidence_sample_hashes,
        "finding_hashes": record.finding_hashes,
        "exception_hashes": record.exception_hashes,
        "remediation_hashes": record.remediation_hashes,
        "retest_hashes": record.retest_hashes,
        "reviewer_action_hashes": record.reviewer_action_hashes,
        "validity_start": record.validity_start,
        "validity_end": record.validity_end,
        "supersedes_record_id": record.supersedes_record_id,
    }
    return hash_obj(body)


def _signature(record: TechnicalTestingRecord, *, signer_ref: str) -> str:
    return hash_obj({"record_hash": record.record_hash, "signer_ref": signer_ref})


def _hashes(items: list[dict[str, object]], key: str) -> list[str]:
    return sorted(str(item[key]) for item in items if key in item)


def _pick(payload: dict[str, object], keys: list[str]) -> dict[str, object]:
    return {key: payload[key] for key in keys if key in payload}


def _nested(payload: dict[str, object], first: str, second: str) -> object:
    parent = payload.get(first)
    if isinstance(parent, dict):
        return cast("dict[str, object]", parent).get(second)
    return None


def _string_list(value: object) -> list[str]:
    if not isinstance(value, list):
        return []
    return [str(item) for item in cast("list[Any]", value)]
