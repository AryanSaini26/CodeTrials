"""Transaction Intent supersession helpers."""

from __future__ import annotations

from codetrials.exchange.common import hash_obj
from codetrials.transactions.intents.normalize import normalize_intent
from codetrials.transactions.intents.schema import TransactionIntent


def supersede_intent(intent: TransactionIntent, changes: dict[str, object]) -> TransactionIntent:
    data = intent.model_dump(mode="json")
    data.update(changes)
    data["intent_id"] = ""
    data["intent_version"] = intent.intent_version + 1
    data["supersedes_intent_hash"] = hash_obj(intent.model_dump(mode="json"))
    return normalize_intent(data)
