"""Signed Answer Evidence Records for TrustOps v4.5."""

from __future__ import annotations

from typing import cast

from pydantic import BaseModel, ConfigDict, Field

from codetrials.exchange.common import hash_obj
from codetrials.exchange.signing import FixtureProvider, SigningProvider
from codetrials.trustops.answers import AnswerSet
from codetrials.trustops.privacy import assert_trustops_public_artifact

RECORD_TOKEN_TYPE = "codetrials-trustops-answer-evidence-record"


class AnswerEvidenceRecord(BaseModel):
    """A signed, source-free answer evidence record."""

    model_config = ConfigDict(extra="forbid")

    schema_version: str = "4.5"
    token_type: str = RECORD_TOKEN_TYPE
    answer_id: str
    requirement_id: str
    requirement_version: str
    support_status: str
    evidence_hashes: list[str]
    evidence_ids: list[str]
    verification_result: str
    freshness_bucket: str
    source_systems: list[str]
    provenance_hash: str
    limitations: list[str]
    human_approval: str
    answer_version: str
    signature_algorithm: str
    key_id: str
    signature: str
    reason_codes: list[str] = Field(default_factory=list)
    privacy: str = "source-free signed answer evidence record"

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_trustops_public_artifact(payload, source="trustops-answer-record.json")
        return payload


def build_answer_records(
    answer_set: AnswerSet,
    provider: SigningProvider | None = None,
) -> list[AnswerEvidenceRecord]:
    """Build signed answer evidence records from a source-free answer set."""

    signer = provider or FixtureProvider()
    records: list[AnswerEvidenceRecord] = []
    for answer in answer_set.answers:
        unsigned: dict[str, object] = {
            "schema_version": "4.5",
            "token_type": RECORD_TOKEN_TYPE,
            "answer_id": str(answer["answer_id"]),
            "requirement_id": str(answer["requirement_id"]),
            "requirement_version": str(answer["requirement_version"]),
            "support_status": str(answer["support_status"]),
            "evidence_hashes": cast("list[str]", answer.get("evidence_hashes", [])),
            "evidence_ids": cast("list[str]", answer.get("evidence_ids", [])),
            "verification_result": str(answer["verification_result"]),
            "freshness_bucket": str(answer["freshness_bucket"]),
            "source_systems": cast("list[str]", answer.get("source_systems", [])),
            "provenance_hash": hash_obj(answer),
            "limitations": cast("list[str]", answer.get("limitations", [])),
            "human_approval": str(answer.get("human_approval", "missing")),
            "answer_version": str(answer.get("answer_version", "1")),
            "signature_algorithm": signer.algorithm(),
            "key_id": signer.key_id(),
            "reason_codes": cast("list[str]", answer.get("reason_codes", [])),
            "privacy": "source-free signed answer evidence record",
        }
        assert_trustops_public_artifact(unsigned, source="trustops-answer-record-unsigned.json")
        signature = signer.sign(unsigned)
        records.append(AnswerEvidenceRecord.model_validate({**unsigned, "signature": signature}))
    return records


def verify_answer_record(
    record: AnswerEvidenceRecord | dict[str, object],
    provider: SigningProvider | None = None,
) -> tuple[bool, tuple[str, ...]]:
    """Verify a signed answer evidence record. Fails closed."""

    signer = provider or FixtureProvider()
    payload = record.to_public_dict() if isinstance(record, AnswerEvidenceRecord) else dict(record)
    signature = payload.pop("signature", None)
    if payload.get("token_type") != RECORD_TOKEN_TYPE:
        return (False, ("TRUSTOPS_SIGNATURE_INVALID",))
    if not isinstance(signature, str):
        return (False, ("TRUSTOPS_SIGNATURE_INVALID",))
    if not signer.verify(payload, signature):
        return (False, ("TRUSTOPS_SIGNATURE_INVALID",))
    return (True, ("TRUSTOPS_RECORD_VERIFIED",))
