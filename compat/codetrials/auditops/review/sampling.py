"""Source-free evidence sampling for AuditOps reviewer workspaces."""

from __future__ import annotations

import random
from typing import Literal

from pydantic import Field

from codetrials.auditops.execution import ExecutionRun
from codetrials.auditops.models import SourceFreeAuditOpsModel, TestingResultStatus
from codetrials.auditops.privacy import assert_auditops_public_artifact
from codetrials.exchange.common import hash_obj

SamplingMethod = Literal[
    "full_population",
    "random_sample",
    "risk_based",
    "change_based",
    "reviewer_selected",
    "exception_sample",
]

_RISKY_STATUSES: frozenset[TestingResultStatus] = frozenset(
    {
        "failed",
        "inconclusive",
        "environment_invalid",
        "evidence_missing",
        "reviewer_required",
        "passed_with_observations",
    }
)


class EvidenceSampleItem(SourceFreeAuditOpsModel):
    """One source-free test result selected for review."""

    test_id: str
    control_id: str
    result_status: TestingResultStatus
    inclusion_reasons: list[str] = Field(default_factory=list)
    evidence_hash: str

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="auditops-evidence-sample-item.json")
        return payload


class EvidenceSamplingProvenance(SourceFreeAuditOpsModel):
    """Source-free sampling provenance."""

    population_category: str = "test_results"
    sampling_method: SamplingMethod
    selection_seed: str | None = None
    population_size: int
    sample_size: int
    inclusion_reasons: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="auditops-sampling-provenance.json")
        return payload


def _empty_items() -> list[EvidenceSampleItem]:
    return []


class EvidenceSample(SourceFreeAuditOpsModel):
    """Deterministic source-free evidence sample."""

    sample_id: str
    run_id: str
    plan_id: str
    provenance: EvidenceSamplingProvenance
    items: list[EvidenceSampleItem] = Field(default_factory=_empty_items)
    sample_hash: str
    reason_codes: list[str] = Field(default_factory=list)

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="auditops-evidence-sample.json")
        return payload


def build_evidence_sample(
    run: ExecutionRun | dict[str, object],
    *,
    method: SamplingMethod = "risk_based",
    sample_size: int | None = None,
    seed: str | None = "auditops-fixture-seed",
    selected_test_ids: list[str] | None = None,
) -> EvidenceSample:
    """Build a deterministic source-free sample from normalized test results."""

    current = run if isinstance(run, ExecutionRun) else ExecutionRun.model_validate(run)
    population = sorted(current.results, key=lambda result: result.test_id)
    selected_ids = _select_ids(
        population=[result.test_id for result in population],
        risk_ids=[
            result.test_id for result in population if result.status in _RISKY_STATUSES
        ],
        method=method,
        sample_size=sample_size,
        seed=seed,
        selected_test_ids=selected_test_ids,
    )
    selected = [result for result in population if result.test_id in selected_ids]
    items = [
        EvidenceSampleItem(
            test_id=result.test_id,
            control_id=result.control_id,
            result_status=result.status,
            evidence_hash=result.evidence_hash,
            inclusion_reasons=_inclusion_reasons(result.status, method),
        )
        for result in selected
    ]
    body = [_stable(item.to_public_dict()) for item in items]
    provenance = EvidenceSamplingProvenance(
        sampling_method=method,
        selection_seed=seed if method == "random_sample" else None,
        population_size=len(population),
        sample_size=len(items),
        inclusion_reasons=sorted({reason for item in items for reason in item.inclusion_reasons}),
        limitations=[
            "source-free sample references hashes and status categories only",
            "reviewer judgment remains required for professional conclusions",
        ],
    )
    sample_hash = hash_obj(
        {
            "run_id": current.run_id,
            "plan_id": current.plan_id,
            "method": method,
            "items": body,
            "provenance": _stable(provenance.to_public_dict()),
        }
    )
    sample = EvidenceSample(
        sample_id=f"sample-{sample_hash[:12]}",
        run_id=current.run_id,
        plan_id=current.plan_id,
        provenance=provenance,
        items=items,
        sample_hash=sample_hash,
        reason_codes=["AUDITOPS_PROFESSIONAL_JUDGMENT_REQUIRED"],
    )
    sample.to_public_dict()
    return sample


def _select_ids(
    *,
    population: list[str],
    risk_ids: list[str],
    method: SamplingMethod,
    sample_size: int | None,
    seed: str | None,
    selected_test_ids: list[str] | None,
) -> set[str]:
    desired = len(population) if sample_size is None else max(0, min(sample_size, len(population)))
    if method == "full_population":
        return set(population)
    if method == "reviewer_selected":
        if not selected_test_ids:
            raise ValueError("reviewer_selected sample requires selected test IDs")
        unknown = sorted(set(selected_test_ids) - set(population))
        if unknown:
            raise ValueError(f"unknown selected test IDs: {', '.join(unknown)}")
        return set(selected_test_ids[:desired] if sample_size is not None else selected_test_ids)
    if method == "random_sample":
        shuffled = list(population)
        random.Random(seed or "auditops-fixture-seed").shuffle(shuffled)
        return set(shuffled[:desired])
    if method == "risk_based":
        ordered = risk_ids + [test_id for test_id in population if test_id not in risk_ids]
        return set(ordered[:desired])
    if method == "exception_sample":
        return set(risk_ids[:desired])
    if method == "change_based":
        change_ids = [
            test_id
            for test_id in population
            if any(token in test_id for token in ("mcp", "tool", "change", "release"))
        ]
        ordered = change_ids + [test_id for test_id in population if test_id not in change_ids]
        return set(ordered[:desired])
    raise ValueError(f"unsupported sampling method: {method}")


def _inclusion_reasons(status: TestingResultStatus, method: SamplingMethod) -> list[str]:
    reasons = [f"sampling_method:{method}"]
    if status in _RISKY_STATUSES:
        reasons.append("risk_status_selected")
    return reasons


def _stable(payload: dict[str, object]) -> dict[str, object]:
    stable = dict(payload)
    stable.pop("generated_at", None)
    return stable
