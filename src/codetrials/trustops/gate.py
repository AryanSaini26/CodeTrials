"""Commercial evidence gate and feature-freeze guard for TrustOps v4.5."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from codetrials.trustops.models import CommercialEvidenceMode, SourceFreeModel
from codetrials.trustops.privacy import assert_trustops_public_artifact

REQUIRED_MARKET_CORPUS: dict[str, int] = {
    "agent_security_questionnaires": 10,
    "agent_vendors": 5,
    "enterprise_reviewers": 5,
    "security_review_blockers": 3,
    "paid_design_partners": 1,
}


class CorpusEvidence(BaseModel):
    """Source-free counts for observed v4.5 market evidence."""

    model_config = ConfigDict(extra="forbid")

    agent_security_questionnaires: int = Field(default=0, ge=0)
    agent_vendors: int = Field(default=0, ge=0)
    enterprise_reviewers: int = Field(default=0, ge=0)
    security_review_blockers: int = Field(default=0, ge=0)
    paid_design_partners: int = Field(default=0, ge=0)
    observed_problem_validated: bool = False
    design_partner_ready: bool = False
    paid_pilot_active: bool = False

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_trustops_public_artifact(payload, source="trustops-market-corpus.json")
        return payload


class TrustOpsGateResult(SourceFreeModel):
    """Source-free commercial/readiness gate result."""

    mode: CommercialEvidenceMode
    corpus: dict[str, int]
    missing: dict[str, int]
    reason_codes: list[str]
    technical_completion_can_advance_mode: Literal[False] = False
    next_human_action: str

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_trustops_public_artifact(payload, source="trustops-gate-result.json")
        return payload


class FeatureMapping(BaseModel):
    """A proposed feature's source-free link to observed review/pilot evidence."""

    model_config = ConfigDict(extra="forbid")

    feature_id: str
    mapping_kind: Literal[
        "questionnaire_question_category",
        "evidence_request_category",
        "paid_pilot_blocker",
        "framework_change",
        "none",
    ]
    mapped_category: str | None = None
    approval_status: Literal["unreviewed", "approved", "rejected"] = "unreviewed"

    @field_validator("feature_id")
    @classmethod
    def feature_id_is_public(cls, value: str) -> str:
        if not value or any(ch.isspace() for ch in value):
            raise ValueError("feature_id must be a compact public identifier")
        return value

    @field_validator("mapped_category")
    @classmethod
    def category_is_source_free(cls, value: str | None) -> str | None:
        if value is None:
            return None
        text = value.strip()
        if not text or len(text) > 80:
            raise ValueError("mapped_category must be concise source-free category text")
        return text


def evaluate_corpus(corpus: CorpusEvidence) -> TrustOpsGateResult:
    """Return the most advanced commercial mode supported by observed source-free evidence."""

    values = corpus.model_dump(mode="json")
    missing = {
        key: max(0, required - int(values.get(key, 0)))
        for key, required in REQUIRED_MARKET_CORPUS.items()
    }
    corpus_complete = all(amount == 0 for amount in missing.values())
    if corpus_complete and corpus.paid_pilot_active and corpus.paid_design_partners >= 1:
        mode: CommercialEvidenceMode = "commercially_proven"
        reason_codes = ["TRUSTOPS_COMMERCIALLY_PROVEN"]
        next_human_action = "record renewal/reference evidence before expanding claims"
    elif corpus.design_partner_ready and corpus.paid_design_partners >= 1:
        mode = "paid_pilot_active" if corpus.paid_pilot_active else "design_partner_ready"
        reason_codes = (
            ["TRUSTOPS_PAID_PILOT_ACTIVE"]
            if corpus.paid_pilot_active
            else ["TRUSTOPS_DESIGN_PARTNER_READY"]
        )
        next_human_action = "complete paid pilot evidence and review blockers"
    elif corpus.observed_problem_validated:
        mode = "observed_problem_validated"
        reason_codes = ["TRUSTOPS_OBSERVED_PROBLEM_VALIDATED"]
        next_human_action = "secure design partner readiness evidence"
    else:
        mode = "fixture_research"
        reason_codes = ["TRUSTOPS_FIXTURE_RESEARCH_ONLY", "TRUSTOPS_MARKET_CORPUS_INCOMPLETE"]
        next_human_action = (
            "collect source-free observed corpus counts before making commercial claims"
        )
    result = TrustOpsGateResult(
        mode=mode,
        corpus={key: int(values.get(key, 0)) for key in REQUIRED_MARKET_CORPUS},
        missing=missing,
        reason_codes=reason_codes,
        next_human_action=next_human_action,
    )
    result.to_public_dict()
    return result


def evaluate_feature_mapping(mapping: FeatureMapping) -> dict[str, object]:
    """Enforce the feature-freeze rule for v4.5 work."""

    allowed = mapping.mapping_kind != "none" and mapping.approval_status == "approved"
    payload: dict[str, object] = {
        "schema_version": "4.5",
        "feature_id": mapping.feature_id,
        "decision": "feature_allowed" if allowed else "deferred_by_scope",
        "mapping_kind": mapping.mapping_kind,
        "mapped_category": mapping.mapped_category or "unmapped",
        "approval_status": mapping.approval_status,
        "reason_codes": (
            ["TRUSTOPS_FEATURE_ALLOWED"]
            if allowed
            else ["TRUSTOPS_FEATURE_DEFERRED_BY_SCOPE"]
        ),
        "privacy": "source-free feature-freeze decision; observed details remain private",
    }
    assert_trustops_public_artifact(payload, source="trustops-feature-gate.json")
    return payload

