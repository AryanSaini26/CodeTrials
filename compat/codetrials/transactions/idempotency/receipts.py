"""Verified cached effect results returned for safe duplicate delivery."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from codetrials.exchange.common import hash_obj


class EffectResultReceipt(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = "4.9"
    fingerprint: str
    result_hash: str
    outcome_category: str
    recorded_at: str
    expires_at: str
    verified: bool
    receipt_hash: str


def build_result_receipt(
    *,
    fingerprint: str,
    result: object,
    outcome_category: str,
    recorded_at: str,
    expires_at: str,
    verified: bool,
) -> EffectResultReceipt:
    values = {
        "fingerprint": fingerprint,
        "result_hash": hash_obj(result),
        "outcome_category": outcome_category,
        "recorded_at": recorded_at,
        "expires_at": expires_at,
        "verified": verified,
    }
    return EffectResultReceipt(
        fingerprint=fingerprint,
        result_hash=hash_obj(result),
        outcome_category=outcome_category,
        recorded_at=recorded_at,
        expires_at=expires_at,
        verified=verified,
        receipt_hash=hash_obj(values),
    )
