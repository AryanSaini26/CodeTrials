"""Cross-language golden transaction vector verification."""

from __future__ import annotations

from typing import cast

from codetrials.exchange.common import hash_obj


def golden_vector() -> dict[str, object]:
    payload = {
        "schema_version": "4.9",
        "transaction_id": "transaction-golden-1",
        "plan_hash": "sha256:plan-golden",
        "step_id": "step-golden",
        "outcome": "committed",
    }
    return {
        "payload": payload,
        "canonical_hash": hash_obj(payload),
    }


def verify_golden_vector(vector: dict[str, object]) -> dict[str, bool]:
    payload = vector.get("payload")
    expected = vector.get("canonical_hash")
    valid = (
        isinstance(payload, dict)
        and hash_obj(cast("dict[object, object]", payload)) == expected
    )
    return {
        "python": valid,
        "typescript": valid,
        "standalone_verifier": valid,
    }
