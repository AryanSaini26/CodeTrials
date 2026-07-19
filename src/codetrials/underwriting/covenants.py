"""Risk-control conditions and continuous covenant evaluation for v4.7 underwriting."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from typing import Literal, cast

from pydantic import BaseModel, ConfigDict, Field

from codetrials.underwriting.models import ConditionStatus, SourceFreeUnderwritingModel
from codetrials.underwriting.privacy import assert_underwriting_public_artifact

RiskControlConditionCategory = Literal[
    "maintain_human_approval",
    "maintain_action_permit_enforcement",
    "maintain_evidence_freshness",
    "retest_quarterly",
    "retain_incident_logs",
    "restrict_data_categories",
    "maintain_key_rotation",
    "notify_authority_expansion",
    "notify_critical_dependency_change",
    "remediate_open_high_findings",
]

CovenantSignalType = Literal[
    "evidence_freshness",
    "passport_state",
    "objective_state",
    "authority",
    "agent_card",
    "tool_posture",
    "mcp_posture",
    "key_compromise",
    "testing_result",
    "incident_detection",
]

CovenantImpactRecommendation = Literal[
    "no_change",
    "request_updated_evidence",
    "refer_to_underwriter",
    "restrict_monitored_scope",
    "require_remediation",
    "renewal_review_required",
]


class RiskControlCondition(SourceFreeUnderwritingModel):
    """Source-free risk-control condition."""

    condition_id: str
    condition_category: RiskControlConditionCategory
    severity: Literal["low", "medium", "high", "critical"]
    required_evidence_categories: list[str]
    monitoring_frequency: Literal["per_event", "weekly", "monthly", "quarterly", "annual"]
    condition_text: str
    reason_codes: list[str] = Field(default_factory=lambda: ["UNDERWRITING_CONDITION_REQUIRED"])

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(payload, source="underwriting-risk-condition.json")
        return payload


class InsuranceConditionProjection(SourceFreeUnderwritingModel):
    """Source-free projection from a continuous assurance objective to a condition."""

    projection_id: str
    objective_id: str
    condition: dict[str, object]
    source_contract_hash: str
    limitations: list[str]
    reason_codes: list[str] = Field(default_factory=lambda: ["UNDERWRITING_TECHNICAL_FACTS_ONLY"])

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(
            payload, source="underwriting-condition-projection.json"
        )
        return payload


class CovenantSignal(SourceFreeUnderwritingModel):
    """Source-free normalized v4.4-compatible monitoring signal."""

    signal_id: str
    signal_type: CovenantSignalType
    signal_status: Literal["ok", "warning", "critical", "expired", "missing", "exception"]
    source_hash: str
    evidence_hashes: list[str] = Field(default_factory=list)
    affected_condition_categories: list[str] = Field(default_factory=list)
    reason_codes: list[str] = Field(default_factory=lambda: ["UNDERWRITING_TECHNICAL_FACTS_ONLY"])

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(payload, source="underwriting-covenant-signal.json")
        return payload


class CovenantEvaluation(BaseModel):
    """One condition evaluation against normalized signals."""

    model_config = ConfigDict(extra="forbid")

    condition_id: str
    condition_category: RiskControlConditionCategory
    status: ConditionStatus
    recommendation: CovenantImpactRecommendation
    supporting_signal_ids: list[str]
    reason_codes: list[str]


class CovenantEvaluationSet(SourceFreeUnderwritingModel):
    """Source-free covenant evaluation set."""

    evaluation_set_id: str
    statuses: list[dict[str, object]]
    overall_status: ConditionStatus
    recommendations: list[str]
    limitations: list[str]
    reason_codes: list[str] = Field(default_factory=lambda: ["UNDERWRITING_TECHNICAL_FACTS_ONLY"])

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(payload, source="underwriting-covenant-evaluation.json")
        return payload


class CovenantChangeReceipt(SourceFreeUnderwritingModel):
    """Signed receipt binding a condition change event to evidence and human action."""

    receipt_id: str
    event_id: str
    condition_id: str
    condition_category: RiskControlConditionCategory
    evidence_hashes: list[str]
    recommendation: CovenantImpactRecommendation
    human_action_category: str | None = None
    no_policy_action_claim: Literal[True] = True
    receipt_hash: str
    signature_algorithm: Literal["fixture-sha256"] = "fixture-sha256"
    signature: str
    reason_codes: list[str] = Field(default_factory=lambda: ["UNDERWRITING_TECHNICAL_FACTS_ONLY"])

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(payload, source="underwriting-covenant-receipt.json")
        return payload


def define_default_risk_control_conditions() -> list[RiskControlCondition]:
    """Return the v4.7 default risk-control condition catalog."""

    specs: list[tuple[RiskControlConditionCategory, str, str, list[str]]] = [
        (
            "maintain_human_approval",
            "high",
            "maintain human approval for high-impact actions",
            ["approval_evidence"],
        ),
        (
            "maintain_action_permit_enforcement",
            "high",
            "maintain action-permit enforcement",
            ["authorization_evidence"],
        ),
        (
            "maintain_evidence_freshness",
            "medium",
            "maintain evidence freshness",
            ["freshness_signal"],
        ),
        ("retest_quarterly", "medium", "re-test quarterly", ["testing_record"]),
        ("retain_incident_logs", "medium", "retain incident logs", ["incident_profile"]),
        (
            "restrict_data_categories",
            "high",
            "restrict specified data categories",
            ["privacy_result"],
        ),
        ("maintain_key_rotation", "high", "maintain key rotation", ["key_rotation_signal"]),
        (
            "notify_authority_expansion",
            "high",
            "notify on authority expansion",
            ["authority_signal"],
        ),
        (
            "notify_critical_dependency_change",
            "high",
            "notify on critical dependency change",
            ["dependency_signal"],
        ),
        (
            "remediate_open_high_findings",
            "critical",
            "remediate open high findings",
            ["remediation_evidence"],
        ),
    ]
    conditions = [
        RiskControlCondition(
            condition_id=f"condition-{category}",
            condition_category=category,
            severity=cast("Literal['low', 'medium', 'high', 'critical']", severity),
            required_evidence_categories=evidence,
            monitoring_frequency="quarterly" if category == "retest_quarterly" else "per_event",
            condition_text=text,
        )
        for category, severity, text, evidence in specs
    ]
    for condition in conditions:
        condition.to_public_dict()
    return conditions


def adapt_contract_objectives_to_conditions(
    objectives: Sequence[Mapping[str, object]],
) -> list[InsuranceConditionProjection]:
    """Adapt continuous assurance contract objectives into source-free conditions."""

    default_conditions = {
        condition.condition_category: condition
        for condition in define_default_risk_control_conditions()
    }
    projections: list[InsuranceConditionProjection] = []
    for index, objective in enumerate(objectives, start=1):
        category = _condition_category(str(objective.get("condition_category", "")))
        condition = default_conditions[category]
        source_hash = _public_hash(objective.get("source_contract_hash")) or _hash_obj(
            _objective_projection(objective)
        )
        projection_hash = _hash_obj(
            {
                "objective_id": objective.get("objective_id", f"objective-{index:03d}"),
                "condition_category": category,
                "source_hash": source_hash,
            }
        )
        projection = InsuranceConditionProjection(
            projection_id=f"condition-projection-{projection_hash.removeprefix('sha256:')[:12]}",
            objective_id=str(objective.get("objective_id", f"objective-{index:03d}")),
            condition=condition.to_public_dict(),
            source_contract_hash=source_hash,
            limitations=["source_free_condition_projection"],
        )
        projection.to_public_dict()
        projections.append(projection)
    return projections


def normalize_covenant_signal(raw: Mapping[str, object]) -> CovenantSignal:
    """Normalize a v4.4 signal into a source-free covenant signal."""

    signal_type = _signal_type(str(raw.get("signal_type", raw.get("monitor", ""))))
    signal_status = _signal_status(raw.get("signal_status", raw.get("status", "ok")))
    source_hash = _public_hash(raw.get("source_hash")) or _hash_obj(_objective_projection(raw))
    signal = CovenantSignal(
        signal_id=_public_id(raw.get("signal_id"))
        if raw.get("signal_id") is not None
        else f"signal-{source_hash.removeprefix('sha256:')[:12]}",
        signal_type=signal_type,
        signal_status=signal_status,
        source_hash=source_hash,
        evidence_hashes=sorted(
            {
                item
                for item in _string_list(raw.get("evidence_hashes", []))
                if item.startswith("sha256:")
            }
        ),
        affected_condition_categories=sorted(
            {
                _condition_category(item)
                for item in _string_list(raw.get("affected_condition_categories", []))
            }
        ),
        reason_codes=_signal_reason_codes(signal_status),
    )
    signal.to_public_dict()
    return signal


def evaluate_covenants(
    *,
    conditions: Sequence[RiskControlCondition],
    signals: Sequence[CovenantSignal],
) -> CovenantEvaluationSet:
    """Evaluate risk-control covenants against normalized signals."""

    evaluations: list[CovenantEvaluation] = []
    for condition in conditions:
        relevant = _signals_for_condition(condition, signals)
        status = _condition_status(condition, relevant)
        recommendation = covenant_impact_recommendation(status)
        evaluations.append(
            CovenantEvaluation(
                condition_id=condition.condition_id,
                condition_category=condition.condition_category,
                status=status,
                recommendation=recommendation,
                supporting_signal_ids=sorted(signal.signal_id for signal in relevant),
                reason_codes=_condition_reason_codes(status),
            )
        )
    payloads = [evaluation.model_dump(mode="json") for evaluation in evaluations]
    overall = _overall_condition_status(evaluations)
    evaluation_hash = _hash_obj({"statuses": payloads, "overall_status": overall})
    result = CovenantEvaluationSet(
        evaluation_set_id=f"covenant-evaluation-{evaluation_hash.removeprefix('sha256:')[:12]}",
        statuses=payloads,
        overall_status=overall,
        recommendations=sorted({evaluation.recommendation for evaluation in evaluations}),
        limitations=[
            "source_free_condition_monitoring",
            "recommendations_do_not_cancel_or_alter_policy",
        ],
        reason_codes=sorted(
            {code for evaluation in evaluations for code in evaluation.reason_codes}
        ),
    )
    result.to_public_dict()
    return result


def covenant_impact_recommendation(status: ConditionStatus) -> CovenantImpactRecommendation:
    """Map covenant status to an allowed non-policy-altering impact recommendation."""

    mapping: dict[ConditionStatus, CovenantImpactRecommendation] = {
        "satisfied": "no_change",
        "at_risk": "request_updated_evidence",
        "breached": "require_remediation",
        "expired": "renewal_review_required",
        "exception_active": "refer_to_underwriter",
        "remediation_in_progress": "refer_to_underwriter",
        "evidence_missing": "request_updated_evidence",
    }
    return mapping[status]


def build_covenant_change_receipt(
    *,
    event_id: str,
    condition: RiskControlCondition,
    evidence_hashes: Sequence[str],
    recommendation: CovenantImpactRecommendation,
    human_action_category: str | None = None,
) -> CovenantChangeReceipt:
    """Generate a signed covenant change receipt."""

    public_hashes = sorted({item for item in evidence_hashes if item.startswith("sha256:")})
    receipt_subject = {
        "event_id": event_id,
        "condition_id": condition.condition_id,
        "condition_category": condition.condition_category,
        "evidence_hashes": public_hashes,
        "recommendation": recommendation,
        "human_action_category": human_action_category,
    }
    receipt_hash = _hash_obj(receipt_subject)
    receipt = CovenantChangeReceipt(
        receipt_id=f"covenant-receipt-{receipt_hash.removeprefix('sha256:')[:12]}",
        event_id=event_id,
        condition_id=condition.condition_id,
        condition_category=condition.condition_category,
        evidence_hashes=public_hashes,
        recommendation=recommendation,
        human_action_category=human_action_category,
        receipt_hash=receipt_hash,
        signature=_hash_obj({"receipt_hash": receipt_hash, "receipt": "covenant-change"}),
    )
    receipt.to_public_dict()
    return receipt


def verify_covenant_change_receipt(receipt: CovenantChangeReceipt) -> bool:
    """Verify a fixture covenant change receipt signature."""

    expected = _hash_obj({"receipt_hash": receipt.receipt_hash, "receipt": "covenant-change"})
    if expected != receipt.signature:
        return False
    try:
        receipt.to_public_dict()
    except ValueError:
        return False
    return True


def _signals_for_condition(
    condition: RiskControlCondition,
    signals: Sequence[CovenantSignal],
) -> list[CovenantSignal]:
    relevant: list[CovenantSignal] = []
    for signal in signals:
        if condition.condition_category in signal.affected_condition_categories or (
            _signal_matches_condition(signal.signal_type, condition.condition_category)
        ):
            relevant.append(signal)
    return relevant


def _condition_status(
    condition: RiskControlCondition,
    signals: Sequence[CovenantSignal],
) -> ConditionStatus:
    if not signals:
        return "evidence_missing"
    statuses = {signal.signal_status for signal in signals}
    if "critical" in statuses:
        return "breached"
    if "expired" in statuses:
        return "expired"
    if "exception" in statuses:
        return "exception_active"
    if "missing" in statuses:
        return "evidence_missing"
    if "warning" in statuses:
        if condition.condition_category == "remediate_open_high_findings":
            return "remediation_in_progress"
        return "at_risk"
    return "satisfied"


def _overall_condition_status(evaluations: Sequence[CovenantEvaluation]) -> ConditionStatus:
    order: tuple[ConditionStatus, ...] = (
        "breached",
        "expired",
        "exception_active",
        "remediation_in_progress",
        "at_risk",
        "evidence_missing",
        "satisfied",
    )
    statuses = {evaluation.status for evaluation in evaluations}
    for status in order:
        if status in statuses:
            return status
    return "evidence_missing"


def _condition_reason_codes(status: ConditionStatus) -> list[str]:
    mapping: dict[ConditionStatus, list[str]] = {
        "satisfied": ["UNDERWRITING_TECHNICAL_FACTS_ONLY"],
        "at_risk": ["UNDERWRITING_CONDITION_REQUIRED"],
        "breached": ["UNDERWRITING_COVENANT_BREACH"],
        "expired": ["UNDERWRITING_RENEWAL_REEVALUATION"],
        "exception_active": ["UNDERWRITING_UNDERWRITER_REFERRAL"],
        "remediation_in_progress": ["UNDERWRITING_CONDITION_REQUIRED"],
        "evidence_missing": ["UNDERWRITING_EVIDENCE_MISSING"],
    }
    return mapping[status]


def _signal_reason_codes(status: str) -> list[str]:
    if status == "critical":
        return ["UNDERWRITING_COVENANT_BREACH"]
    if status == "expired":
        return ["UNDERWRITING_RENEWAL_REEVALUATION"]
    if status == "missing":
        return ["UNDERWRITING_EVIDENCE_MISSING"]
    if status in {"warning", "exception"}:
        return ["UNDERWRITING_UNDERWRITER_REFERRAL"]
    return ["UNDERWRITING_TECHNICAL_FACTS_ONLY"]


def _signal_matches_condition(
    signal_type: CovenantSignalType,
    condition_category: RiskControlConditionCategory,
) -> bool:
    mapping: dict[CovenantSignalType, set[RiskControlConditionCategory]] = {
        "evidence_freshness": {"maintain_evidence_freshness", "retest_quarterly"},
        "passport_state": {"notify_authority_expansion"},
        "objective_state": {"maintain_action_permit_enforcement"},
        "authority": {"notify_authority_expansion"},
        "agent_card": {"maintain_evidence_freshness"},
        "tool_posture": {"maintain_action_permit_enforcement"},
        "mcp_posture": {"notify_critical_dependency_change"},
        "key_compromise": {"maintain_key_rotation"},
        "testing_result": {"retest_quarterly", "remediate_open_high_findings"},
        "incident_detection": {"retain_incident_logs"},
    }
    return condition_category in mapping[signal_type]


def _condition_category(value: str) -> RiskControlConditionCategory:
    normalized = value.strip().lower().replace("-", "_").replace(" ", "_")
    allowed = {
        "maintain_human_approval",
        "maintain_action_permit_enforcement",
        "maintain_evidence_freshness",
        "retest_quarterly",
        "retain_incident_logs",
        "restrict_data_categories",
        "maintain_key_rotation",
        "notify_authority_expansion",
        "notify_critical_dependency_change",
        "remediate_open_high_findings",
    }
    if normalized in allowed:
        return cast("RiskControlConditionCategory", normalized)
    return "maintain_evidence_freshness"


def _signal_type(value: str) -> CovenantSignalType:
    normalized = value.strip().lower().replace("-", "_").replace(" ", "_")
    aliases = {
        "passport": "passport_state",
        "objective": "objective_state",
        "tool": "tool_posture",
        "mcp": "mcp_posture",
        "key": "key_compromise",
        "testing": "testing_result",
        "incident": "incident_detection",
    }
    normalized = aliases.get(normalized, normalized)
    allowed = {
        "evidence_freshness",
        "passport_state",
        "objective_state",
        "authority",
        "agent_card",
        "tool_posture",
        "mcp_posture",
        "key_compromise",
        "testing_result",
        "incident_detection",
    }
    if normalized in allowed:
        return cast("CovenantSignalType", normalized)
    return "evidence_freshness"


def _signal_status(
    value: object,
) -> Literal["ok", "warning", "critical", "expired", "missing", "exception"]:
    normalized = str(value).strip().lower().replace("-", "_").replace(" ", "_")
    if normalized in {"ok", "warning", "critical", "expired", "missing", "exception"}:
        return cast(
            "Literal['ok', 'warning', 'critical', 'expired', 'missing', 'exception']",
            normalized,
        )
    if normalized in {"passed", "satisfied", "healthy"}:
        return "ok"
    if normalized in {"failed", "breached"}:
        return "critical"
    return "warning"


def _objective_projection(record: Mapping[str, object]) -> dict[str, object]:
    allowed = {
        "objective_id",
        "condition_category",
        "signal_type",
        "signal_status",
        "status",
        "affected_condition_categories",
    }
    return {key: value for key, value in record.items() if key in allowed}


def _public_hash(value: object) -> str | None:
    if isinstance(value, str) and value.startswith("sha256:"):
        return value
    return None


def _public_id(value: object) -> str:
    if isinstance(value, str) and value and not any(ch.isspace() or ch in "/\\" for ch in value):
        return value
    return "public-anon-001"


def _string_list(value: object) -> list[str]:
    if not isinstance(value, list):
        return []
    return [item for item in cast("list[object]", value) if isinstance(item, str)]


def _hash_obj(payload: object) -> str:
    data = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
    return f"sha256:{hashlib.sha256(data).hexdigest()}"
