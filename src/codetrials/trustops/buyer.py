"""Buyer-room verification and receipts for TrustOps v4.5."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from codetrials.exchange.common import hash_obj
from codetrials.exchange.signing import FixtureProvider, SigningProvider
from codetrials.trustops.privacy import assert_trustops_public_artifact
from codetrials.trustops.records import AnswerEvidenceRecord, verify_answer_record


class BuyerRequirementProfile(BaseModel):
    """Source-free buyer requirement profile."""

    model_config = ConfigDict(extra="forbid")

    profile_id: str
    required_categories: list[str]
    accept_limited: bool = True


class BuyerReviewReceipt(BaseModel):
    """Signed source-free receipt for buyer-side verification."""

    model_config = ConfigDict(extra="forbid")

    schema_version: str = "4.5"
    review_id: str
    verified_count: int
    unsupported_count: int
    decision_category: str
    requirement_categories: list[str]
    record_hashes: list[str]
    reason_codes: list[str] = Field(default_factory=list)
    signature_algorithm: str
    key_id: str
    signature: str
    privacy: str = "source-free buyer review receipt; buyer decisions remain local"

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_trustops_public_artifact(payload, source="trustops-buyer-receipt.json")
        return payload


def verify_for_buyer(
    *,
    review_id: str,
    profile: BuyerRequirementProfile,
    records: list[AnswerEvidenceRecord],
    provider: SigningProvider | None = None,
) -> BuyerReviewReceipt:
    """Verify answer records against a buyer profile and sign a source-free receipt."""

    signer = provider or FixtureProvider()
    required = set(profile.required_categories)
    verified = 0
    unsupported = 0
    record_hashes: list[str] = []
    reason_codes: list[str] = []
    categories_seen: set[str] = set()
    for record in records:
        ok, reasons = verify_answer_record(record, signer)
        record_hashes.append(hash_obj(record.to_public_dict()))
        category = record.requirement_id.removeprefix("req-")
        categories_seen.add(category)
        if not ok:
            unsupported += 1
            reason_codes.extend(reasons)
            continue
        if record.support_status == "verified" or (
            profile.accept_limited and record.support_status == "verified_with_limitations"
        ):
            verified += 1
        elif category in required:
            unsupported += 1
            reason_codes.extend(record.reason_codes or ["TRUSTOPS_EVIDENCE_ABSENT"])
    missing = sorted(required - categories_seen)
    unsupported += len(missing)
    if missing:
        reason_codes.append("TRUSTOPS_BUYER_VERIFICATION_FAILED")
    decision = "buyer_supported" if unsupported == 0 else "buyer_requires_review"
    unsigned: dict[str, object] = {
        "schema_version": "4.5",
        "review_id": review_id,
        "verified_count": verified,
        "unsupported_count": unsupported,
        "decision_category": decision,
        "requirement_categories": sorted(required),
        "record_hashes": record_hashes,
        "reason_codes": sorted(set(reason_codes)),
        "signature_algorithm": signer.algorithm(),
        "key_id": signer.key_id(),
        "privacy": "source-free buyer review receipt; buyer decisions remain local",
    }
    assert_trustops_public_artifact(unsigned, source="trustops-buyer-receipt-unsigned.json")
    return BuyerReviewReceipt.model_validate({**unsigned, "signature": signer.sign(unsigned)})
