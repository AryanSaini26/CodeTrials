"""Deterministic Transaction Intent normalization."""

from __future__ import annotations

from typing import cast

from codetrials.exchange.common import make_id
from codetrials.transactions.intents.schema import TransactionIntent


def normalize_intent(payload: object) -> TransactionIntent:
    if not isinstance(payload, dict):
        raise ValueError("Transaction Intent input must be an object")
    data = dict(cast("dict[str, object]", payload))
    for field in (
        "allowed_outcomes",
        "prohibited_outcomes",
        "resource_categories",
        "limitations",
    ):
        value = data.get(field, [])
        if isinstance(value, list):
            data[field] = sorted({str(item) for item in cast("list[object]", value)})
    authority = data.get("authority")
    if isinstance(authority, dict):
        authority_data = dict(cast("dict[str, object]", authority))
        for field in ("capability_categories", "resource_categories", "limitations"):
            value = authority_data.get(field, [])
            if isinstance(value, list):
                authority_data[field] = sorted({
                    str(item) for item in cast("list[object]", value)
                })
        data["authority"] = authority_data
    if not data.get("intent_id"):
        seed = {key: value for key, value in data.items() if key != "intent_id"}
        data["intent_id"] = make_id("transaction-intent", [seed])
    return TransactionIntent.model_validate(data)
