"""Commercial proof-sprint state and feature-freeze gates for v4.4.1.

This module deliberately tracks only source-free commercial evidence. Real account names, contacts,
notes, prices, objections, and contract status belong in the gitignored private workspace under
``.codetrials/commercial/private/``. Public summaries use anonymous account IDs, pipeline stages,
pricing bands, categories, and state names only.
"""

from __future__ import annotations

import json
import os
import re
import tempfile
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, cast, get_args

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator

from codetrials.commercial.privacy import assert_commercial_public_asset

SCHEMA_VERSION = "4.4.1"

CommercialState = Literal[
    "technically_ready",
    "launch_assets_ready",
    "outreach_in_progress",
    "qualified_problem_found",
    "paid_pilot_proposed",
    "paid_pilot_signed",
    "paid_pilot_in_progress",
    "paid_pilot_completed",
    "annual_contract_proposed",
    "commercially_proven",
    "commercial_validation_failed",
]

PipelineStage = Literal[
    "researched",
    "introduction_requested",
    "contacted",
    "responded",
    "discovery_scheduled",
    "discovery_completed",
    "qualified",
    "technical_followup",
    "pilot_candidate",
    "proposal_sent",
    "security_review",
    "verbal_commit",
    "contract_sent",
    "paid",
    "pilot_active",
    "converted",
    "closed_lost",
    "nurture",
]

ApprovalStatus = Literal["unreviewed", "rejected", "approved"]
EvidenceKind = Literal["technical_check", "template", "observed_field_evidence"]
PricingBand = Literal[
    "unknown",
    "assessment_band",
    "design_partner_band",
    "standard_pilot_band",
    "annual_vendor_band",
    "annual_enterprise_band",
    "combined_annual_band",
]

_ACCOUNT_ID = re.compile(r"^acct-[a-z0-9][a-z0-9-]{2,48}$")
_PUBLIC_TEXT = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 _./:#()'+,&;-]{1,240}$")

_ORDER: tuple[CommercialState, ...] = (
    "technically_ready",
    "launch_assets_ready",
    "outreach_in_progress",
    "qualified_problem_found",
    "paid_pilot_proposed",
    "paid_pilot_signed",
    "paid_pilot_in_progress",
    "paid_pilot_completed",
    "annual_contract_proposed",
    "commercially_proven",
    "commercial_validation_failed",
)

_HUMAN_STATES: frozenset[CommercialState] = frozenset({
    "outreach_in_progress",
    "qualified_problem_found",
    "paid_pilot_proposed",
    "paid_pilot_signed",
    "paid_pilot_in_progress",
    "paid_pilot_completed",
    "annual_contract_proposed",
    "commercially_proven",
    "commercial_validation_failed",
})

_FEATURE_MIN_STAGE: frozenset[PipelineStage] = frozenset({
    "qualified",
    "technical_followup",
    "pilot_candidate",
    "proposal_sent",
    "security_review",
    "verbal_commit",
    "contract_sent",
    "paid",
    "pilot_active",
    "converted",
})

_PRIVATE_DIRS: tuple[str, ...] = (
    "account-research",
    "call-notes",
    "proposals",
    "contract-status",
    "pilot-observations",
    "customer-feedback",
)


class FeatureFreezeRequest(BaseModel):
    """A source-free product-feature request that must precede any new feature."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["4.4.1"] = SCHEMA_VERSION
    requesting_account: str
    current_pipeline_stage: PipelineStage
    blocked_pilot_step: str
    contract_value_hypothesis: PricingBand = "unknown"
    existing_workaround: str
    reason_current_platform_cannot_solve: str
    security_effect: str
    approval_status: ApprovalStatus = "unreviewed"
    note: str | None = None
    label: Literal["source_free_commercial_gate"] = "source_free_commercial_gate"

    @field_validator("requesting_account")
    @classmethod
    def account_is_anonymous(cls, value: str) -> str:
        if not _ACCOUNT_ID.fullmatch(value):
            raise ValueError("requesting_account must be an anonymous acct-* ID")
        return value

    @field_validator(
        "blocked_pilot_step",
        "existing_workaround",
        "reason_current_platform_cannot_solve",
        "security_effect",
        "note",
    )
    @classmethod
    def public_text_only(cls, value: str | None) -> str | None:
        if value is None:
            return None
        if not _PUBLIC_TEXT.fullmatch(value.strip()):
            raise ValueError("field must be concise source-free category text")
        return value.strip()

    @model_validator(mode="after")
    def validate_meaningful_gate(self) -> FeatureFreezeRequest:
        if (
            self.current_pipeline_stage not in _FEATURE_MIN_STAGE
            and self.approval_status == "approved"
        ):
            raise ValueError(
                "approved feature requests require a qualified or later pipeline stage"
            )
        return self

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_commercial_public_asset(payload, source="feature-freeze-request.json")
        return payload


class FeatureFreezeDecision(BaseModel):
    """A source-free decision produced by the feature-freeze gate."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["4.4.1"] = SCHEMA_VERSION
    decision: Literal["feature_allowed", "feature_blocked"]
    reason_codes: list[str]
    requesting_account: str
    current_pipeline_stage: PipelineStage
    approval_status: ApprovalStatus
    next_action: str
    generated_at: str
    privacy: Literal[
        "source-free feature-freeze decision; account names and notes stay private"
    ] = "source-free feature-freeze decision; account names and notes stay private"

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_commercial_public_asset(payload, source="feature-freeze-decision.json")
        return payload


class CommercialStateRecord(BaseModel):
    """The public/source-free proof-sprint state."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["4.4.1"] = SCHEMA_VERSION
    state: CommercialState = "technically_ready"
    evidence_kind: EvidenceKind = "technical_check"
    evidence_summary: str = "technical baseline exists; no human commercial evidence recorded"
    updated_at: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())
    human_evidence_required_for_next_state: bool = True
    privacy: Literal[
        "source-free commercial state; real account names, contacts, notes, prices, and "
        "contracts stay private"
    ] = (
        "source-free commercial state; real account names, contacts, notes, prices, and contracts "
        "stay private"
    )

    @field_validator("evidence_summary")
    @classmethod
    def summary_is_public(cls, value: str) -> str:
        if not _PUBLIC_TEXT.fullmatch(value.strip()):
            raise ValueError("evidence_summary must be concise source-free category text")
        return value.strip()

    @model_validator(mode="after")
    def human_states_need_observed_evidence(self) -> CommercialStateRecord:
        if self.state in _HUMAN_STATES and self.evidence_kind != "observed_field_evidence":
            raise ValueError("human commercial states require observed_field_evidence")
        return self

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_commercial_public_asset(payload, source="commercial-proof-sprint-state.json")
        return payload


class CommercialValidationFailureInput(BaseModel):
    """Source-free evidence for closing the sprint as commercially unvalidated."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["4.4.1"] = SCHEMA_VERSION
    qualified_interviews: int = Field(ge=0)
    no_credible_payer_exists: bool = False
    no_paid_pilot_signature: bool = False
    pain_low_priority: bool = False
    bundled_platforms_sufficient: bool = False
    implementation_heavily_custom: bool = False
    no_annual_value_after_assessment: bool = False
    evidence_summary: str = "source-free interview evidence"
    label: Literal["source_free_commercial_gate"] = "source_free_commercial_gate"

    @field_validator("evidence_summary")
    @classmethod
    def failure_summary_is_public(cls, value: str) -> str:
        if not _PUBLIC_TEXT.fullmatch(value.strip()):
            raise ValueError("evidence_summary must be concise source-free category text")
        return value.strip()

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_commercial_public_asset(payload, source="commercial-validation-failure-input.json")
        return payload


@dataclass(frozen=True, slots=True)
class ProofSprintDoctorCheck:
    """One proof-sprint setup check."""

    name: str
    status: Literal["ok", "warn", "fail"]
    detail: str

    def to_public_dict(self) -> dict[str, object]:
        return {"name": self.name, "status": self.status, "detail": self.detail}


def commercial_base(repo_root: Path) -> Path:
    return repo_root / ".codetrials" / "commercial"


def commercial_latest(repo_root: Path) -> Path:
    return commercial_base(repo_root) / "latest"


def commercial_private(repo_root: Path) -> Path:
    return commercial_base(repo_root) / "private"


def proof_sprint_state_path(repo_root: Path) -> Path:
    return commercial_latest(repo_root) / "proof-sprint-state.json"


def init_proof_sprint(repo_root: Path) -> dict[str, object]:
    """Create the local commercial proof-sprint layout and initial source-free state."""

    latest = commercial_latest(repo_root)
    private = commercial_private(repo_root)
    latest.mkdir(parents=True, exist_ok=True)
    private.mkdir(parents=True, exist_ok=True)
    for name in _PRIVATE_DIRS:
        (private / name).mkdir(parents=True, exist_ok=True)
    _touch_private_scaffolds(private)
    path = proof_sprint_state_path(repo_root)
    if not path.is_file():
        write_state(repo_root, CommercialStateRecord())
    return proof_sprint_status(repo_root)


def proof_sprint_status(repo_root: Path) -> dict[str, object]:
    """Return a source-free proof-sprint status summary."""

    state = load_state(repo_root)
    private = commercial_private(repo_root)
    stage_counts = _pipeline_stage_counts(private / "pipeline.json")
    payload: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "state": state.to_public_dict(),
        "layout": {
            "latest_present": commercial_latest(repo_root).is_dir(),
            "private_present": private.is_dir(),
            "private_subdirs_present": [
                name for name in _PRIVATE_DIRS if (private / name).is_dir()
            ],
        },
        "pipeline_stage_counts": stage_counts,
        "commercially_proven": state.state == "commercially_proven",
        "next_human_action": (
            "build_first_fifty_account_target_list_and_send_first_ten_personalized_messages"
        ),
        "privacy": "source-free proof-sprint status; no names, contacts, notes, or exact prices",
    }
    assert_commercial_public_asset(payload, source="commercial-proof-sprint-status.json")
    return payload


def proof_sprint_doctor(repo_root: Path) -> list[ProofSprintDoctorCheck]:
    """Check the local commercial proof-sprint setup without reading private content."""

    private = commercial_private(repo_root)
    checks = [
        ProofSprintDoctorCheck(
            "commercial latest directory",
            "ok" if commercial_latest(repo_root).is_dir() else "fail",
            ".codetrials/commercial/latest exists"
            if commercial_latest(repo_root).is_dir()
            else "run codetrials commercial proof-sprint init",
        ),
        ProofSprintDoctorCheck(
            "commercial private directory",
            "ok" if private.is_dir() else "fail",
            ".codetrials/commercial/private exists"
            if private.is_dir()
            else "private workspace missing",
        ),
        ProofSprintDoctorCheck(
            "state machine",
            "ok" if proof_sprint_state_path(repo_root).is_file() else "fail",
            "source-free proof-sprint state present"
            if proof_sprint_state_path(repo_root).is_file()
            else "state file missing",
        ),
    ]
    for name in _PRIVATE_DIRS:
        checks.append(
            ProofSprintDoctorCheck(
                f"private {name}",
                "ok" if (private / name).is_dir() else "warn",
                f"private/{name} present"
                if (private / name).is_dir()
                else f"private/{name} not created yet",
            )
        )
    return checks


def load_state(repo_root: Path) -> CommercialStateRecord:
    path = proof_sprint_state_path(repo_root)
    if not path.is_file():
        return CommercialStateRecord()
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(f"invalid proof-sprint state json: {error}") from error
    try:
        return CommercialStateRecord.model_validate(raw)
    except ValidationError as error:
        raise ValueError(_validation_message(error)) from error


def write_state(repo_root: Path, state: CommercialStateRecord) -> Path:
    """Atomically persist the source-free state."""

    return _atomic_write_json(proof_sprint_state_path(repo_root), state.to_public_dict())


def transition_state(
    repo_root: Path,
    *,
    state: CommercialState,
    evidence_kind: EvidenceKind,
    evidence_summary: str,
) -> CommercialStateRecord:
    """Move the state machine only when the supplied evidence kind is allowed."""

    current = load_state(repo_root)
    if state in _HUMAN_STATES and evidence_kind != "observed_field_evidence":
        raise ValueError("technical checks cannot advance human commercial states")
    if state == "commercially_proven" and current.state != "annual_contract_proposed":
        raise ValueError("commercially_proven requires the annual-contract-proposed state first")
    record = CommercialStateRecord(
        state=state,
        evidence_kind=evidence_kind,
        evidence_summary=evidence_summary,
        human_evidence_required_for_next_state=state != "commercially_proven",
    )
    write_state(repo_root, record)
    return record


def evaluate_feature_request(request: FeatureFreezeRequest) -> FeatureFreezeDecision:
    """Return the fail-closed feature-freeze decision."""

    reason_codes: list[str] = []
    if request.current_pipeline_stage not in _FEATURE_MIN_STAGE:
        reason_codes.append("FEATURE_REQUIRES_QUALIFIED_OR_LATER_ACCOUNT")
    if request.approval_status != "approved":
        reason_codes.append("FEATURE_REQUIRES_APPROVAL")
    if request.contract_value_hypothesis == "unknown":
        reason_codes.append("FEATURE_REQUIRES_CONTRACT_VALUE_HYPOTHESIS")
    if not request.reason_current_platform_cannot_solve:
        reason_codes.append("FEATURE_REQUIRES_PLATFORM_GAP")
    allowed = not reason_codes
    if allowed:
        reason_codes.append("FEATURE_FREEZE_EXCEPTION_APPROVED")
    return FeatureFreezeDecision(
        decision="feature_allowed" if allowed else "feature_blocked",
        reason_codes=reason_codes,
        requesting_account=request.requesting_account,
        current_pipeline_stage=request.current_pipeline_stage,
        approval_status=request.approval_status,
        next_action=(
            "scope_minimal_security_relevant_change"
            if allowed
            else "use_existing_platform_or_record_missing_customer_evidence"
        ),
        generated_at=datetime.now(UTC).isoformat(),
    )


def feature_request_template() -> dict[str, object]:
    """Return a public-safe template for recording a feature-freeze exception request."""

    template = FeatureFreezeRequest(
        requesting_account="acct-example",
        current_pipeline_stage="qualified",
        blocked_pilot_step="pilot provisioning",
        contract_value_hypothesis="design_partner_band",
        existing_workaround="manual operator review",
        reason_current_platform_cannot_solve="missing reusable adapter boundary",
        security_effect="reduces reliance on manual permit review",
        approval_status="unreviewed",
    ).to_public_dict()
    template["note"] = (
        "Replace acct-example with an anonymous account ID. Store real names and notes only under "
        ".codetrials/commercial/private/."
    )
    assert_commercial_public_asset(template, source="feature-freeze-template.json")
    return template


def load_feature_request(path: Path) -> FeatureFreezeRequest:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(f"invalid feature request json: {error}") from error
    try:
        return FeatureFreezeRequest.model_validate(raw)
    except ValidationError as error:
        raise ValueError(_validation_message(error)) from error


def commercial_state_order() -> tuple[CommercialState, ...]:
    return _ORDER


def commercial_validation_failure_reasons() -> tuple[str, ...]:
    """Return the fail-fast reasons that can move the sprint to validation-failed."""

    return (
        "forty_qualified_interviews_without_credible_payer",
        "no_prospect_will_sign_paid_pilot",
        "pain_consistently_low_priority",
        "existing_bundled_platforms_considered_sufficient",
        "implementation_heavily_custom_every_time",
        "no_annual_value_after_assessment",
    )


def commercial_validation_failure_template() -> dict[str, object]:
    """Return the source-free validation-failure gate template."""

    template = CommercialValidationFailureInput(
        qualified_interviews=40,
        no_credible_payer_exists=False,
        no_paid_pilot_signature=False,
        pain_low_priority=False,
        bundled_platforms_sufficient=False,
        implementation_heavily_custom=False,
        no_annual_value_after_assessment=False,
    ).to_public_dict()
    template["reason_codes"] = list(commercial_validation_failure_reasons())
    template["hard_stop"] = "if this gate passes, stop startup expansion instead of building v4.5"
    assert_commercial_public_asset(template, source="commercial-validation-failure-template.json")
    return template


def evaluate_commercial_validation_failure(
    payload: CommercialValidationFailureInput,
) -> dict[str, object]:
    """Evaluate whether commercial validation has failed after enough real interviews."""

    reason_codes: list[str] = []
    if payload.qualified_interviews >= 40 and payload.no_credible_payer_exists:
        reason_codes.append("forty_qualified_interviews_without_credible_payer")
    if payload.no_paid_pilot_signature:
        reason_codes.append("no_prospect_will_sign_paid_pilot")
    if payload.pain_low_priority:
        reason_codes.append("pain_consistently_low_priority")
    if payload.bundled_platforms_sufficient:
        reason_codes.append("existing_bundled_platforms_considered_sufficient")
    if payload.implementation_heavily_custom:
        reason_codes.append("implementation_heavily_custom_every_time")
    if payload.no_annual_value_after_assessment:
        reason_codes.append("no_annual_value_after_assessment")
    failed = payload.qualified_interviews >= 40 and bool(reason_codes)
    result: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "decision": (
            "commercial_validation_failed" if failed else "continue_commercial_validation"
        ),
        "failed": failed,
        "qualified_interviews": payload.qualified_interviews,
        "reason_codes": reason_codes,
        "next_action": (
            "stop_startup_expansion_and_revise_or_close"
            if failed
            else "continue_interviews_or_record_clearer_field_evidence"
        ),
        "hard_stop": failed,
        "label": "source_free_commercial_gate",
    }
    assert_commercial_public_asset(result, source="commercial-validation-failure-result.json")
    return result


def load_commercial_validation_failure(path: Path) -> CommercialValidationFailureInput:
    """Load and validate source-free commercial-validation-failure input."""

    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(f"invalid commercial-validation-failure json: {error}") from error
    try:
        return CommercialValidationFailureInput.model_validate(raw)
    except ValidationError as error:
        raise ValueError(_validation_message(error)) from error


def _touch_private_scaffolds(private: Path) -> None:
    target_list = private / "target-list.csv"
    if not target_list.exists():
        target_list.write_text(
            "anonymous_account_id,real_name_private_only,segment,pipeline_stage,next_action\n",
            encoding="utf-8",
        )
    contacts = private / "contacts.json"
    if not contacts.exists():
        contacts.write_text("{\n  \"contacts\": []\n}\n", encoding="utf-8")
    pipeline = private / "pipeline.json"
    if not pipeline.exists():
        pipeline.write_text(
            json.dumps({"schema_version": SCHEMA_VERSION, "accounts": []}, indent=2) + "\n",
            encoding="utf-8",
        )


def _pipeline_stage_counts(path: Path) -> dict[str, int]:
    if not path.is_file():
        return {}
    try:
        raw: object = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {"invalid_private_pipeline": 1}
    typed_raw: Mapping[str, object] = (
        cast("Mapping[str, object]", raw)
        if isinstance(raw, Mapping)
        else cast("Mapping[str, object]", {})
    )
    accounts = typed_raw.get("accounts")
    if not isinstance(accounts, list):
        return {}
    typed_accounts = cast("list[object]", accounts)
    counter: Counter[str] = Counter()
    allowed = set(get_args(PipelineStage))
    for item in typed_accounts:
        if not isinstance(item, Mapping):
            continue
        account = cast("Mapping[str, object]", item)
        stage = account.get("pipeline_stage")
        if isinstance(stage, str) and stage in allowed:
            counter[stage] += 1
    return dict(sorted(counter.items()))


def _atomic_write_json(path: Path, payload: dict[str, object]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    content = json.dumps(payload, indent=2, sort_keys=True) + "\n"
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(content)
        Path(tmp_name).replace(path)
    except Exception:
        Path(tmp_name).unlink(missing_ok=True)
        raise
    return path


def _validation_message(error: ValidationError) -> str:
    return "; ".join(
        f"{'.'.join(str(part) for part in issue['loc'])}: {issue['msg']} [{issue['type']}]"
        for issue in error.errors()
    )
