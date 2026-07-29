"""Cross-language Operational Twin golden vector."""

from __future__ import annotations

from typing import cast

from codetrials.exchange.common import hash_obj


def golden_vector() -> dict[str, object]:
    payload = {
        "schema_version": "5.0",
        "artifact_type": "codetrials-twin-golden-vector",
        "model_hash": "sha256:model-golden",
        "property_hashes": ["sha256:property-a", "sha256:property-b"],
        "plan_hash": "sha256:plan-golden",
        "verification_status": "state_space_exhausted",
        "bound": 16,
    }
    return {
        "artifact_type": "codetrials-twin-golden-vector",
        "vector_id": "twin-golden-v1",
        "payload": payload,
        "canonical_hash": hash_obj(payload),
    }


def verify_golden_vector(vector: dict[str, object]) -> bool:
    payload = vector.get("payload")
    return (
        vector.get("artifact_type") == "codetrials-twin-golden-vector"
        and isinstance(payload, dict)
        and hash_obj(cast("dict[object, object]", payload))
        == vector.get("canonical_hash")
    )
