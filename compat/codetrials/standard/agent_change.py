"""Versioned schemas for the CodeTrials Agent Change Verification Standard."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal, cast

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

STANDARD_VERSION = "1.0"
FirewallVerdict = Literal["allow", "warn", "block", "require_approval"]
AttestationStatus = Literal["valid", "missing", "invalid"]


class _StandardModel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: str = STANDARD_VERSION

    @field_validator("schema_version")
    @classmethod
    def schema_version_is_supported(cls, value: str) -> str:
        if value != STANDARD_VERSION:
            raise ValueError(f"unsupported schema_version: {value}")
        return value


class ChangeSource(_StandardModel):
    type: Literal["github_pr", "local_diff", "worktree"]
    url: str | None = None
    base_sha: str | None = None
    head_sha: str | None = None


class ChangeAgent(_StandardModel):
    name: str
    vendor: str | None = None
    version: str = "unknown"
    attestation_status: AttestationStatus = "missing"


class AgentChangeRecord(_StandardModel):
    change_id: str
    source: ChangeSource
    agent: ChangeAgent
    intent_certificate_ref: str | None = None
    ai_sbom_ref: str | None = None
    runtime_decision_log_ref: str | None = None
    policy_decision_ref: str | None = None
    policy_proof_ref: str | None = None
    verification_summary_ref: str | None = None
    approval_trail_ref: str | None = None
    intelligence_mapping_ref: str | None = None
    evidence_bundle_ref: str | None = None
    firewall_verdict: FirewallVerdict


class IntentCertificateArtifact(_StandardModel):
    intent_id: str
    task_summary: str
    allowed_domains: list[str] = Field(default_factory=lambda: list[str]())
    forbidden_domains: list[str] = Field(default_factory=lambda: list[str]())


class AgentAttestationArtifact(_StandardModel):
    attestation_id: str
    agent_name: str
    runtime_session_id: str
    base_sha: str
    head_sha: str
    signature: str


class RuntimeDecisionLogArtifact(_StandardModel):
    runtime_session_id: str
    decisions: list[dict[str, Any]] = Field(default_factory=lambda: list[dict[str, Any]]())


class AISBOMArtifact(_StandardModel):
    runtime_session_id: str
    agent_name: str
    evidence_manifest_sha256: str
    summary: dict[str, Any] = Field(default_factory=lambda: dict[str, Any]())


class PolicyDecisionRecordArtifact(_StandardModel):
    decision_id: str
    policy_id: str
    decision: FirewallVerdict
    reasons: list[str] = Field(default_factory=lambda: list[str]())


class PolicyProofArtifact(_StandardModel):
    policy_proof_version: str
    proof_id: str
    source_type: Literal["suite_run", "pr_gate", "runtime_session"]
    source_ref: str
    policy_hash: str
    input_hash: str
    decision: FirewallVerdict
    matched_rules: list[dict[str, Any]] = Field(default_factory=lambda: list[dict[str, Any]]())
    unmatched_required_rules: list[str] = Field(default_factory=lambda: list[str]())
    evaluation_time_ms: int
    decision_engine_version: str
    policy_snapshot: dict[str, Any] = Field(default_factory=lambda: dict[str, Any]())
    input_summary: dict[str, Any] = Field(default_factory=lambda: dict[str, Any]())
    signature: str


class VerificationSummaryArtifact(_StandardModel):
    status: Literal["passed", "failed", "blocked", "error"]
    checks: list[dict[str, Any]] = Field(default_factory=lambda: list[dict[str, Any]]())


class ApprovalTrailArtifact(_StandardModel):
    approvals: list[dict[str, Any]] = Field(default_factory=lambda: list[dict[str, Any]]())


class IntelligenceMappingArtifact(_StandardModel):
    advisories: list[dict[str, Any]] = Field(default_factory=lambda: list[dict[str, Any]]())
    mitigations: list[dict[str, Any]] = Field(default_factory=lambda: list[dict[str, Any]]())


class SignedEvidenceBundleArtifact(_StandardModel):
    bundle_id: str
    manifest_sha256: str
    signature: str | None = None
    artifact_count: int = 0


class PRFirewallVerdictArtifact(_StandardModel):
    verdict: FirewallVerdict
    reasons: list[str] = Field(default_factory=lambda: list[str]())
    evaluated_at: str | None = None


@dataclass(frozen=True, slots=True)
class StandardArtifact:
    name: str
    title: str
    model: type[_StandardModel]
    description: str

    @property
    def schema_filename(self) -> str:
        return f"{self.name.replace('_', '-')}.schema.json"


@dataclass(frozen=True, slots=True)
class StandardValidationResult:
    artifact_name: str
    valid: bool
    errors: tuple[str, ...]


STANDARD_ARTIFACTS: tuple[StandardArtifact, ...] = (
    StandardArtifact(
        "agent_change_record",
        "Agent Change Record",
        AgentChangeRecord,
        "Top-level manifest binding every AI-generated software-change artifact.",
    ),
    StandardArtifact(
        "intent_certificate",
        "Intent Certificate",
        IntentCertificateArtifact,
        "Human/task intent and declared scope for the change.",
    ),
    StandardArtifact(
        "agent_attestation",
        "Agent Attestation",
        AgentAttestationArtifact,
        "Signed claim binding an agent identity to a runtime session and commit range.",
    ),
    StandardArtifact(
        "runtime_decision_log",
        "Runtime Decision Log",
        RuntimeDecisionLogArtifact,
        "Allow/block/stage/approval decisions emitted during execution.",
    ),
    StandardArtifact(
        "ai_sbom",
        "AI-SBOM",
        AISBOMArtifact,
        "Supply-chain summary of agent actions and evidence hashes.",
    ),
    StandardArtifact(
        "policy_decision_record",
        "Policy Decision Record",
        PolicyDecisionRecordArtifact,
        "Compiled policy decision and reasons for this change.",
    ),
    StandardArtifact(
        "policy_proof",
        "Policy Proof",
        PolicyProofArtifact,
        "Tamper-evident proof binding policy rules, inputs, and decision hashes.",
    ),
    StandardArtifact(
        "verification_summary",
        "Verification Summary",
        VerificationSummaryArtifact,
        "Public/hidden/security verification outcome summary.",
    ),
    StandardArtifact(
        "approval_trail",
        "Code Owner Approval Trail",
        ApprovalTrailArtifact,
        "Review and approval evidence for owners/humans.",
    ),
    StandardArtifact(
        "intelligence_mapping",
        "Intelligence Advisory Mapping",
        IntelligenceMappingArtifact,
        "Relevant advisories, findings, and mitigations considered.",
    ),
    StandardArtifact(
        "signed_evidence_bundle",
        "Signed Evidence Bundle",
        SignedEvidenceBundleArtifact,
        "Tamper-evident evidence bundle metadata.",
    ),
    StandardArtifact(
        "pr_firewall_verdict",
        "PR Firewall Verdict",
        PRFirewallVerdictArtifact,
        "Merge-facing verdict produced by PR Firewall.",
    ),
)

_BY_NAME = {artifact.name: artifact for artifact in STANDARD_ARTIFACTS}
_REQUIRED_RECORD_REFS = {
    "intent_certificate_ref": "Intent Certificate",
    "ai_sbom_ref": "AI-SBOM",
    "runtime_decision_log_ref": "Runtime Decision Log",
    "policy_decision_ref": "Policy Decision Record",
    "verification_summary_ref": "Verification Summary",
    "approval_trail_ref": "Code Owner Approval Trail",
    "intelligence_mapping_ref": "Intelligence Advisory Mapping",
    "evidence_bundle_ref": "Signed Evidence Bundle",
}


def list_standard_artifacts() -> tuple[StandardArtifact, ...]:
    return STANDARD_ARTIFACTS


def schema_for_artifact(name: str) -> dict[str, Any]:
    artifact = _artifact(name)
    schema = artifact.model.model_json_schema()
    schema["$id"] = f"https://codetrials.local/standards/{STANDARD_VERSION}/{artifact.name}"
    schema["title"] = artifact.title
    schema["description"] = artifact.description
    return schema


def export_standard_schemas(out: Path) -> tuple[Path, ...]:
    out.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for artifact in STANDARD_ARTIFACTS:
        path = out / artifact.schema_filename
        path.write_text(
            json.dumps(schema_for_artifact(artifact.name), indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        written.append(path)
    index = out / "index.json"
    index.write_text(
        json.dumps(
            {
                "standard": "CodeTrials Agent Change Verification Standard",
                "version": STANDARD_VERSION,
                "artifacts": [
                    {
                        "name": artifact.name,
                        "title": artifact.title,
                        "schema": artifact.schema_filename,
                    }
                    for artifact in STANDARD_ARTIFACTS
                ],
            },
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )
    written.append(index)
    return tuple(written)


def load_standard_record(path: Path) -> dict[str, Any]:
    return cast("dict[str, Any]", json.loads(path.read_text(encoding="utf-8")))


def validate_standard_file(path: Path) -> StandardValidationResult:
    data = load_standard_record(path)
    return validate_standard_record(data)


def validate_standard_record(data: dict[str, Any]) -> StandardValidationResult:
    artifact_name = _infer_artifact(data)
    artifact = _artifact(artifact_name)
    errors: list[str] = []
    try:
        parsed = artifact.model.model_validate(data)
    except ValidationError as error:
        errors.extend(_validation_messages(error))
        return StandardValidationResult(
            artifact_name=artifact.name,
            valid=False,
            errors=tuple(errors),
        )
    if isinstance(parsed, AgentChangeRecord):
        errors.extend(_agent_change_errors(parsed))
    return StandardValidationResult(
        artifact_name=artifact.name,
        valid=not errors,
        errors=tuple(errors),
    )


def explain_standard_record(data: dict[str, Any]) -> tuple[str, ...]:
    result = validate_standard_record(data)
    lines = [
        f"Artifact: {result.artifact_name}",
        f"Verdict: {'valid' if result.valid else 'invalid'}",
    ]
    if result.errors:
        lines.append("Missing/invalid pieces:")
        lines.extend(f"- {error}" for error in result.errors)
    else:
        lines.append("All required standard pieces are present.")
    return tuple(lines)


def validate_pr_standard(
    pr_url: str,
    *,
    record: dict[str, Any] | None = None,
) -> StandardValidationResult:
    if record is None:
        record = build_agent_change_record(pr_url=pr_url).model_dump()
    if str(cast("dict[str, Any]", record.get("source", {})).get("url", "")) != pr_url:
        result = validate_standard_record(record)
        return StandardValidationResult(
            artifact_name=result.artifact_name,
            valid=False,
            errors=(*result.errors, f"record source.url does not match PR URL: {pr_url}"),
        )
    return validate_standard_record(record)


def build_agent_change_record(
    *,
    pr_url: str,
    intent_certificate_path: Path | None = None,
    attestation_path: Path | None = None,
    ai_sbom_path: Path | None = None,
    evidence_bundle_path: Path | None = None,
    policy_decision_path: Path | None = None,
    policy_proof_path: Path | None = None,
    verification_summary_path: Path | None = None,
    approval_trail_path: Path | None = None,
    runtime_decision_log_path: Path | None = None,
    intelligence_mapping_path: Path | None = None,
) -> AgentChangeRecord:
    agent = ChangeAgent(name="unknown", vendor=None, version="unknown")
    source = ChangeSource(type="github_pr", url=pr_url)
    if attestation_path is not None:
        agent, source = _agent_and_source_from_attestation(attestation_path, pr_url)
    return AgentChangeRecord(
        change_id=f"github-pr:{pr_url}",
        source=source,
        agent=agent,
        intent_certificate_ref=_ref(intent_certificate_path),
        ai_sbom_ref=_ref(ai_sbom_path),
        runtime_decision_log_ref=_ref(runtime_decision_log_path),
        policy_decision_ref=_ref(policy_decision_path),
        policy_proof_ref=_ref(policy_proof_path),
        verification_summary_ref=_ref(verification_summary_path),
        approval_trail_ref=_ref(approval_trail_path),
        intelligence_mapping_ref=_ref(intelligence_mapping_path),
        evidence_bundle_ref=_ref(evidence_bundle_path),
        firewall_verdict="require_approval",
    )


def _agent_and_source_from_attestation(
    path: Path, pr_url: str
) -> tuple[ChangeAgent, ChangeSource]:
    from codetrials.control_plane import load_attestation, verify_attestation

    try:
        attestation = load_attestation(path)
        status: AttestationStatus = "valid" if verify_attestation(attestation) else "invalid"
        agent = ChangeAgent(
            name=attestation.agent_name,
            vendor=attestation.agent_vendor,
            version=attestation.adapter_version or "unknown",
            attestation_status=status,
        )
        source = ChangeSource(
            type="github_pr",
            url=pr_url,
            base_sha=attestation.base_sha,
            head_sha=attestation.head_sha,
        )
        return agent, source
    except Exception:
        return (
            ChangeAgent(name="unknown", attestation_status="invalid"),
            ChangeSource(type="github_pr", url=pr_url),
        )


def _agent_change_errors(record: AgentChangeRecord) -> tuple[str, ...]:
    errors: list[str] = []
    for field, label in _REQUIRED_RECORD_REFS.items():
        if getattr(record, field) in (None, ""):
            errors.append(f"missing {label} reference ({field})")
    if record.agent.attestation_status != "valid":
        errors.append(f"agent attestation is {record.agent.attestation_status}")
    if record.source.type == "github_pr":
        if not record.source.url:
            errors.append("github_pr source requires url")
        if not record.source.base_sha:
            errors.append("github_pr source requires base_sha")
        if not record.source.head_sha:
            errors.append("github_pr source requires head_sha")
    return tuple(errors)


def _validation_messages(error: ValidationError) -> tuple[str, ...]:
    messages: list[str] = []
    for item in error.errors():
        location = ".".join(str(part) for part in item["loc"])
        messages.append(f"{location}: {item['msg']}")
    return tuple(messages)


def _infer_artifact(data: dict[str, Any]) -> str:
    if "change_id" in data and "firewall_verdict" in data:
        return "agent_change_record"
    if "intent_id" in data:
        return "intent_certificate"
    if "attestation_id" in data or ("signature" in data and "agent_name" in data):
        return "agent_attestation"
    if "decisions" in data and "runtime_session_id" in data:
        return "runtime_decision_log"
    if "evidence_manifest_sha256" in data and "agent_name" in data:
        return "ai_sbom"
    if "policy_id" in data and "decision" in data:
        return "policy_decision_record"
    if "policy_proof_version" in data and "input_hash" in data:
        return "policy_proof"
    if "checks" in data and "status" in data:
        return "verification_summary"
    if "approvals" in data:
        return "approval_trail"
    if "advisories" in data or "mitigations" in data:
        return "intelligence_mapping"
    if "bundle_id" in data and "manifest_sha256" in data:
        return "signed_evidence_bundle"
    if "verdict" in data and "reasons" in data:
        return "pr_firewall_verdict"
    raise ValueError("cannot infer standard artifact type")


def _artifact(name: str) -> StandardArtifact:
    normalized = name.replace("-", "_")
    if normalized not in _BY_NAME:
        raise ValueError(f"unknown standard artifact: {name}")
    return _BY_NAME[normalized]


def _ref(path: Path | None) -> str | None:
    return None if path is None else path.as_posix()
