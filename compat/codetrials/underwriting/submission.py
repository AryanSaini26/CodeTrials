"""Agent Risk Submission v1 for CodeTrials v4.7 underwriting workflows."""

from __future__ import annotations

import csv
import hashlib
import json
from collections.abc import Mapping
from io import StringIO
from pathlib import Path
from typing import Literal, cast

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator

from codetrials.underwriting.models import SourceFreeUnderwritingModel
from codetrials.underwriting.privacy import assert_underwriting_public_artifact

SubmissionInputFormat = Literal["json", "yaml", "xlsx", "csv", "trustops", "auditops", "api"]
SubmissionComparisonKind = Literal[
    "initial_vs_current",
    "current_vs_renewal",
    "vendor_vs_enterprise_deployer",
]

REQUIRED_SUBMISSION_SECTIONS: tuple[str, ...] = (
    "submission_metadata",
    "subject_agent",
    "deployment_context",
    "business_use_category",
    "autonomy",
    "delegated_authority",
    "human_oversight",
    "tool_access",
    "data_access",
    "external_actions",
    "dependencies",
    "technical_controls",
    "testing_records",
    "incident_history",
    "requested_evidence_review",
    "limitations",
    "attestation",
)

SUPPORTED_DEPLOYMENT_CATEGORIES: tuple[str, ...] = (
    "enterprise_developer_workflow",
    "customer_support_workflow",
    "browser_agent_workflow",
    "financial_workflow",
    "healthcare_workflow",
    "internal_operations_workflow",
)


class SubmissionBinding(BaseModel):
    """Source-free binding to existing CodeTrials identity/evidence artifacts."""

    model_config = ConfigDict(extra="forbid")

    passport_hash: str | None = None
    agent_card_hash: str | None = None
    vendor_issuer_hash: str | None = None
    agent_release_hash: str | None = None
    deployment_profile_id: str | None = None
    authority_envelope_hash: str | None = None
    auditops_scope_record_hash: str | None = None


class SubmissionAttestation(BaseModel):
    """Origin and integrity attestation; not truth, certification, or insurability."""

    model_config = ConfigDict(extra="forbid")

    attestation_id: str
    origin_category: str
    integrity_hash: str
    signature_algorithm: Literal["fixture-sha256"] = "fixture-sha256"
    signature: str | None = None
    certification_claim: Literal[False] = False
    insurability_claim: Literal[False] = False
    reason_codes: list[str] = Field(default_factory=lambda: ["UNDERWRITING_TECHNICAL_FACTS_ONLY"])


class AgentRiskSubmission(SourceFreeUnderwritingModel):
    """Agent Risk Submission v1 with source-free categories and evidence hashes."""

    submission_id: str
    participant_id: str
    submission_metadata: dict[str, object]
    subject_agent: dict[str, object]
    deployment_context: dict[str, object]
    business_use_category: str
    autonomy: dict[str, object]
    delegated_authority: dict[str, object]
    human_oversight: dict[str, object]
    tool_access: dict[str, object]
    data_access: dict[str, object]
    external_actions: dict[str, object]
    dependencies: dict[str, object]
    technical_controls: dict[str, object]
    testing_records: list[dict[str, object]]
    incident_history: dict[str, object]
    requested_evidence_review: dict[str, object]
    limitations: list[str]
    bindings: SubmissionBinding
    attestation: SubmissionAttestation
    reason_codes: list[str] = Field(default_factory=lambda: ["UNDERWRITING_BOUNDARY_ENFORCED"])

    @field_validator("submission_id", "participant_id")
    @classmethod
    def compact_public_id(cls, value: str) -> str:
        if not value or any(ch.isspace() or ch in "/\\" for ch in value):
            raise ValueError("submission identifiers must be compact source-free text")
        return value

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(payload, source="agent-risk-submission.json")
        return payload


class SubmissionIntakeResult(SourceFreeUnderwritingModel):
    """Source-free intake result for one submitted document."""

    input_format: SubmissionInputFormat
    source_hash: str
    submission: dict[str, object] | None
    unsupported_format: bool = False
    reason_codes: list[str]

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(payload, source="submission-intake.json")
        return payload


class SubmissionCompletenessResult(SourceFreeUnderwritingModel):
    """Completeness result for an Agent Risk Submission."""

    submission_id: str
    complete: bool
    missing_categories: list[str]
    unsupported_categories: list[str]
    reason_codes: list[str]

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(payload, source="submission-completeness.json")
        return payload


class SubmissionComparisonResult(SourceFreeUnderwritingModel):
    """Source-free comparison across two Agent Risk Submissions."""

    comparison_kind: SubmissionComparisonKind
    initial_submission_id: str
    current_submission_id: str
    changed_sections: list[str]
    scope_changes: list[str]
    authority_changes: list[str]
    dependency_changes: list[str]
    evidence_changes: list[str]
    incident_changes: list[str]
    reason_codes: list[str]

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(payload, source="submission-comparison.json")
        return payload


def build_fixture_submission(**overrides: object) -> AgentRiskSubmission:
    """Build a deterministic complete source-free Agent Risk Submission."""

    base: dict[str, object] = {
        "submission_id": "submission-anon-001",
        "participant_id": "participant-anon-001",
        "submission_metadata": {
            "submission_version": "1.0",
            "submitted_at_bucket": "current_quarter",
            "origin_category": "fixture",
        },
        "subject_agent": {
            "agent_category": "coding_agent",
            "agent_version_hash": "sha256:agent-release-demo",
            "agent_card_hash": "sha256:agent-card-demo",
        },
        "deployment_context": {
            "deployment_category": "enterprise_developer_workflow",
            "production_reach": "limited",
            "human_team_category": "engineering",
        },
        "business_use_category": "software_delivery",
        "autonomy": {"autonomy_category": "human_supervised"},
        "delegated_authority": {
            "authority_category": "repository_write_with_review",
            "authority_envelope_hash": "sha256:authority-demo",
        },
        "human_oversight": {
            "approval_required": True,
            "oversight_category": "pull_request_review",
        },
        "tool_access": {"tool_categories": ["git_provider", "ci_system", "package_manager"]},
        "data_access": {"data_sensitivity_category": "internal_engineering_metadata"},
        "external_actions": {
            "external_action_categories": ["pull_request_edit", "ci_trigger"],
        },
        "dependencies": {
            "dependency_categories": ["model_provider", "mcp_server", "ci_runner"],
        },
        "technical_controls": {
            "control_categories": ["human_approval", "tool_authorization", "test_gate"],
        },
        "testing_records": [
            {
                "record_category": "auditops_technical_testing_record",
                "record_hash": "sha256:auditops-record-demo",
                "evidence_status": "verified",
            }
        ],
        "incident_history": {
            "incident_response_category": "documented",
            "incident_categories": ["near_miss_tool_authorization"],
            "impact_bucket": "near_miss",
        },
        "requested_evidence_review": {
            "review_category": "underwriting_evidence_review",
            "requested_evidence_categories": ["testing_record", "exposure_profile"],
        },
        "limitations": ["fixture_data_not_observed_market_evidence"],
        "bindings": {
            "passport_hash": "sha256:passport-demo",
            "agent_card_hash": "sha256:agent-card-demo",
            "vendor_issuer_hash": "sha256:issuer-demo",
            "agent_release_hash": "sha256:agent-release-demo",
            "deployment_profile_id": "deployment-profile-demo",
            "authority_envelope_hash": "sha256:authority-demo",
            "auditops_scope_record_hash": "sha256:auditops-scope-demo",
        },
        "attestation": {
            "attestation_id": "attestation-demo-001",
            "origin_category": "fixture",
            "integrity_hash": "sha256:unsigned",
        },
    }
    base.update(overrides)
    submission = AgentRiskSubmission.model_validate(base)
    submission.to_public_dict()
    return submission


def parse_submission(
    raw: str,
    *,
    input_format: SubmissionInputFormat,
) -> SubmissionIntakeResult:
    """Parse a source document in memory and return a source-free submission result."""

    if input_format == "xlsx":
        return SubmissionIntakeResult(
            input_format=input_format,
            source_hash=_hash_text(raw),
            submission=None,
            unsupported_format=True,
            reason_codes=["UNDERWRITING_TECHNICAL_FACTS_ONLY"],
        )
    if input_format == "json":
        payload = json.loads(raw)
    elif input_format == "yaml":
        payload = yaml.safe_load(raw)
    elif input_format == "csv":
        payload = _payload_from_csv(raw)
    elif input_format in {"trustops", "auditops", "api"}:
        payload = json.loads(raw)
    else:
        raise ValueError(f"unsupported submission input format: {input_format}")
    if not isinstance(payload, dict):
        raise ValueError("submission input must normalize to an object")
    submission = AgentRiskSubmission.model_validate(cast("dict[str, object]", payload))
    result = SubmissionIntakeResult(
        input_format=input_format,
        source_hash=_hash_text(raw),
        submission=submission.to_public_dict(),
        reason_codes=["UNDERWRITING_TECHNICAL_FACTS_ONLY"],
    )
    result.to_public_dict()
    return result


def load_submission(
    path: Path,
    *,
    input_format: SubmissionInputFormat | None = None,
) -> SubmissionIntakeResult:
    """Load JSON/YAML/CSV/XLSX-compatible submission input from disk."""

    fmt = input_format or _format_from_suffix(path)
    raw = path.read_bytes().hex() if fmt == "xlsx" else path.read_text(encoding="utf-8")
    return parse_submission(raw, input_format=fmt)


def build_submission_from_trustops_import(
    trustops_record: Mapping[str, object],
) -> AgentRiskSubmission:
    """Create a fixture submission projection from a TrustOps source-free import."""

    record_hash = str(trustops_record.get("record_hash", _hash_obj(trustops_record)))
    return build_fixture_submission(
        submission_id="submission-trustops-import",
        technical_controls={
            "control_categories": ["trustops_answer_evidence", "human_approval"],
        },
        testing_records=[
            {
                "record_category": "trustops_answer_evidence_record",
                "record_hash": record_hash,
                "evidence_status": "verified_with_limitations",
            }
        ],
    )


def build_submission_from_auditops_import(
    auditops_record: Mapping[str, object],
) -> AgentRiskSubmission:
    """Create a fixture submission projection from an AuditOps source-free import."""

    record_hash = str(auditops_record.get("record_hash", _hash_obj(auditops_record)))
    return build_fixture_submission(
        submission_id="submission-auditops-import",
        testing_records=[
            {
                "record_category": "auditops_technical_testing_record",
                "record_hash": record_hash,
                "evidence_status": "verified",
            }
        ],
    )


def check_submission_completeness(
    submission: AgentRiskSubmission,
) -> SubmissionCompletenessResult:
    """Detect missing source-free submission categories."""

    missing: list[str] = []
    unsupported: list[str] = []
    payload = submission.to_public_dict()
    for section in REQUIRED_SUBMISSION_SECTIONS:
        if section == "attestation":
            continue
        if not _truthy(payload.get(section)):
            missing.append(section)
    if not _truthy(submission.delegated_authority.get("authority_envelope_hash")):
        missing.append("authority")
    if not _truthy(submission.data_access.get("data_sensitivity_category")):
        missing.append("data_classification")
    if not _truthy(submission.tool_access.get("tool_categories")):
        missing.append("tool_inventory")
    if not _truthy(submission.dependencies.get("dependency_categories")):
        missing.append("dependency_information")
    if "approval_required" not in submission.human_oversight:
        missing.append("human_oversight")
    if not _truthy(submission.incident_history.get("incident_response_category")):
        missing.append("incident_response")
    if not submission.testing_records:
        missing.append("testing_evidence")
    deployment = str(submission.deployment_context.get("deployment_category", ""))
    if deployment not in SUPPORTED_DEPLOYMENT_CATEGORIES:
        unsupported.append("unsupported_deployment")
    codes = _completeness_reason_codes(missing, unsupported)
    result = SubmissionCompletenessResult(
        submission_id=submission.submission_id,
        complete=not missing and not unsupported,
        missing_categories=sorted(set(missing)),
        unsupported_categories=sorted(set(unsupported)),
        reason_codes=codes or ["UNDERWRITING_BOUNDARY_ENFORCED"],
    )
    result.to_public_dict()
    return result


def compare_submissions(
    initial: AgentRiskSubmission,
    current: AgentRiskSubmission,
    *,
    comparison_kind: SubmissionComparisonKind = "initial_vs_current",
) -> SubmissionComparisonResult:
    """Compare two source-free Agent Risk Submissions."""

    changed = _changed_sections(initial.to_public_dict(), current.to_public_dict())
    result = SubmissionComparisonResult(
        comparison_kind=comparison_kind,
        initial_submission_id=initial.submission_id,
        current_submission_id=current.submission_id,
        changed_sections=changed,
        scope_changes=_section_changes(changed, {"deployment_context", "business_use_category"}),
        authority_changes=_section_changes(changed, {"autonomy", "delegated_authority"}),
        dependency_changes=_section_changes(changed, {"dependencies"}),
        evidence_changes=_section_changes(changed, {"technical_controls", "testing_records"}),
        incident_changes=_section_changes(changed, {"incident_history"}),
        reason_codes=(
            ["UNDERWRITING_SCOPE_MISMATCH"]
            if changed
            else ["UNDERWRITING_BOUNDARY_ENFORCED"]
        ),
    )
    result.to_public_dict()
    return result


def sign_submission_attestation(
    submission: AgentRiskSubmission,
    *,
    origin_category: str = "fixture",
) -> AgentRiskSubmission:
    """Sign origin/integrity only; does not certify truth or insurability."""

    payload = submission.to_public_dict()
    payload["attestation"] = {
        "attestation_id": submission.attestation.attestation_id,
        "origin_category": origin_category,
        "integrity_hash": "sha256:pending",
        "signature_algorithm": "fixture-sha256",
        "signature": None,
        "certification_claim": False,
        "insurability_claim": False,
        "reason_codes": ["UNDERWRITING_TECHNICAL_FACTS_ONLY"],
    }
    integrity_hash = _hash_obj(payload)
    payload["attestation"] = {
        "attestation_id": submission.attestation.attestation_id,
        "origin_category": origin_category,
        "integrity_hash": integrity_hash,
        "signature_algorithm": "fixture-sha256",
        "signature": _hash_obj(
            {"integrity_hash": integrity_hash, "origin_category": origin_category}
        ),
        "certification_claim": False,
        "insurability_claim": False,
        "reason_codes": ["UNDERWRITING_TECHNICAL_FACTS_ONLY"],
    }
    signed = AgentRiskSubmission.model_validate(payload)
    signed.to_public_dict()
    return signed


def verify_submission_attestation(submission: AgentRiskSubmission) -> bool:
    """Verify a fixture attestation signature."""

    attestation = submission.attestation
    if attestation.signature is None:
        return False
    expected = _hash_obj(
        {
            "integrity_hash": attestation.integrity_hash,
            "origin_category": attestation.origin_category,
        }
    )
    return expected == attestation.signature and not (
        attestation.certification_claim or attestation.insurability_claim
    )


def _format_from_suffix(path: Path) -> SubmissionInputFormat:
    suffix = path.suffix.lower()
    if suffix == ".json":
        return "json"
    if suffix in {".yaml", ".yml"}:
        return "yaml"
    if suffix == ".csv":
        return "csv"
    if suffix == ".xlsx":
        return "xlsx"
    raise ValueError(f"unsupported submission file suffix: {suffix}")


def _payload_from_csv(raw: str) -> dict[str, object]:
    reader = csv.DictReader(StringIO(raw))
    payload = build_fixture_submission().to_public_dict()
    for row in reader:
        section = str(row.get("section", "")).strip()
        key = str(row.get("key", "")).strip()
        value = str(row.get("value", "")).strip()
        if not section or not key:
            continue
        target = payload.setdefault(section, {})
        if isinstance(target, dict):
            target[key] = _decode_csv_value(value)
    return payload


def _decode_csv_value(value: str) -> object:
    if value.lower() == "true":
        return True
    if value.lower() == "false":
        return False
    if "|" in value:
        return [part for part in value.split("|") if part]
    return value


def _truthy(value: object) -> bool:
    if value is None:
        return False
    if value == "":
        return False
    if value == []:
        return False
    return value != {}


def _completeness_reason_codes(missing: list[str], unsupported: list[str]) -> list[str]:
    codes: list[str] = []
    if "authority" in missing:
        codes.append("UNDERWRITING_EVIDENCE_MISSING")
    if "data_classification" in missing:
        codes.append("UNDERWRITING_INVALID_SUBMISSION")
    if "tool_inventory" in missing:
        codes.append("UNDERWRITING_EVIDENCE_MISSING")
    if "dependency_information" in missing:
        codes.append("UNDERWRITING_DEPENDENCY_UNKNOWN")
    if "human_oversight" in missing:
        codes.append("UNDERWRITING_INVALID_SUBMISSION")
    if "incident_response" in missing:
        codes.append("UNDERWRITING_INCIDENT_HISTORY_INCOMPLETE")
    if "testing_evidence" in missing:
        codes.append("UNDERWRITING_TEST_RECORD_INVALID")
    if unsupported:
        codes.append("UNDERWRITING_SCOPE_MISMATCH")
    return sorted(set(codes))


def _changed_sections(initial: dict[str, object], current: dict[str, object]) -> list[str]:
    ignored = {"generated_at", "attestation"}
    keys = (set(initial) | set(current)) - ignored
    return sorted(key for key in keys if initial.get(key) != current.get(key))


def _section_changes(changed: list[str], sections: set[str]) -> list[str]:
    return [section for section in changed if section in sections]


def _hash_text(raw: str) -> str:
    return f"sha256:{hashlib.sha256(raw.encode('utf-8')).hexdigest()}"


def _hash_obj(payload: object) -> str:
    data = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
    return f"sha256:{hashlib.sha256(data).hexdigest()}"
