"""Binding Transaction Intents to existing authority and Passport evidence."""

from __future__ import annotations

from dataclasses import dataclass

from codetrials.exchange.authority import AuthorityEnvelope
from codetrials.exchange.common import hash_obj
from codetrials.exchange.passport_v2 import PassportVerification
from codetrials.transactions.intents.schema import TransactionIntent


@dataclass(frozen=True, slots=True)
class IntentAuthorityBinding:
    status: str
    intent_hash: str
    authority_hash: str
    passport_hash: str
    reason_codes: tuple[str, ...]

    @property
    def valid(self) -> bool:
        return self.status == "valid"

    def to_dict(self) -> dict[str, object]:
        return {
            "schema_version": "4.9",
            "status": self.status,
            "intent_hash": self.intent_hash,
            "authority_hash": self.authority_hash,
            "passport_hash": self.passport_hash,
            "reason_codes": list(self.reason_codes),
        }


def bind_intent_authority(
    intent: TransactionIntent,
    authority: AuthorityEnvelope,
    passport: PassportVerification,
) -> IntentAuthorityBinding:
    intent_hash = hash_obj(intent.model_dump(mode="json"))
    expected = intent.authority
    reasons: list[str] = []
    if authority.authority_status != "valid":
        reasons.append("TRANSACTION_INTENT_INVALID")
    if passport.passport_status != "valid":
        reasons.append("TRANSACTION_INTENT_INVALID")
    if passport.authority_hash != expected.authority_hash:
        reasons.append("TRANSACTION_INTENT_INVALID")
    if not set(expected.capability_categories).issubset(set(authority.capability_categories)):
        reasons.append("TRANSACTION_INTENT_INVALID")
    if authority.agent_subject_hash != intent.subject_agent_hash:
        reasons.append("TRANSACTION_INTENT_INVALID")
    passport_hash = hash_obj(passport.payload)
    if passport_hash != expected.passport_hash:
        reasons.append("TRANSACTION_INTENT_INVALID")
    return IntentAuthorityBinding(
        status="invalid" if reasons else "valid",
        intent_hash=intent_hash,
        authority_hash=expected.authority_hash,
        passport_hash=expected.passport_hash,
        reason_codes=tuple(sorted(set(reasons))) or ("TRANSACTION_INTENT_AUTHORITY_BOUND",),
    )
