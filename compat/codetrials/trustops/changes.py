"""Freshness and change-impact attenuation for TrustOps v4.5."""

from __future__ import annotations

from typing import cast

from pydantic import BaseModel, ConfigDict, Field

from codetrials.exchange.common import hash_obj
from codetrials.exchange.signing import FixtureProvider, SigningProvider
from codetrials.trustops.answers import AnswerSet
from codetrials.trustops.privacy import assert_trustops_public_artifact


class TrustOpsChangeSignal(BaseModel):
    """Source-free signal projection that may attenuate answers."""

    model_config = ConfigDict(extra="forbid")

    signal_id: str
    affected_requirement_ids: list[str]
    change_category: str
    evidence_status: str
    freshness_bucket: str
    reason_codes: list[str] = Field(default_factory=list)


class TrustOpsChangeSummary(BaseModel):
    """Signed source-free summary of answer status attenuation."""

    model_config = ConfigDict(extra="forbid")

    schema_version: str = "4.5"
    signal_hash: str
    affected_answer_count: int
    changed_answers: list[dict[str, object]]
    signature_algorithm: str
    key_id: str
    signature: str
    privacy: str = "source-free TrustOps change summary; statuses only"

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_trustops_public_artifact(payload, source="trustops-change-summary.json")
        return payload


def attenuate_answers(
    answer_set: AnswerSet,
    signal: TrustOpsChangeSignal,
    provider: SigningProvider | None = None,
) -> tuple[AnswerSet, TrustOpsChangeSummary]:
    """Apply a signal by only preserving or worsening answer support status."""

    signer = provider or FixtureProvider()
    affected = set(signal.affected_requirement_ids)
    changed: list[dict[str, object]] = []
    answers: list[dict[str, object]] = []
    for answer in answer_set.answers:
        item = dict(answer)
        if item["requirement_id"] in affected:
            previous = str(item["support_status"])
            item["support_status"] = _worse_status(previous, signal)
            item["freshness_bucket"] = signal.freshness_bucket
            reasons = item.get("reason_codes", [])
            if isinstance(reasons, list):
                typed_reasons = [str(reason) for reason in cast(list[object], reasons)]
                typed_reasons.extend(signal.reason_codes or ["TRUSTOPS_EVIDENCE_STALE"])
                item["reason_codes"] = sorted(set(typed_reasons))
            changed.append(
                {
                    "answer_id": str(item["answer_id"]),
                    "requirement_id": str(item["requirement_id"]),
                    "previous_status": previous,
                    "new_status": str(item["support_status"]),
                    "reason_codes": item["reason_codes"],
                }
            )
        assert_trustops_public_artifact(item, source="trustops-attenuated-answer.json")
        answers.append(item)
    next_set = AnswerSet(
        answers=answers,
        summary=_summary(answers),
        reason_codes=["TRUSTOPS_ANSWER_OUTDATED"] if changed else [],
    )
    unsigned: dict[str, object] = {
        "schema_version": "4.5",
        "signal_hash": hash_obj(signal.model_dump(mode="json")),
        "affected_answer_count": len(changed),
        "changed_answers": changed,
        "signature_algorithm": signer.algorithm(),
        "key_id": signer.key_id(),
        "privacy": "source-free TrustOps change summary; statuses only",
    }
    assert_trustops_public_artifact(unsigned, source="trustops-change-summary-unsigned.json")
    summary = TrustOpsChangeSummary.model_validate({**unsigned, "signature": signer.sign(unsigned)})
    return (next_set, summary)


def _worse_status(previous: str, signal: TrustOpsChangeSignal) -> str:
    if signal.evidence_status == "conflicting":
        return "conflicting"
    if signal.freshness_bucket == "stale":
        return "stale"
    if previous in {"verified", "verified_with_limitations", "partially_supported"}:
        return "partially_supported"
    return previous


def _summary(answers: list[dict[str, object]]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for answer in answers:
        status = str(answer.get("support_status", "unsupported"))
        counts[status] = counts.get(status, 0) + 1
    return dict(sorted(counts.items()))
