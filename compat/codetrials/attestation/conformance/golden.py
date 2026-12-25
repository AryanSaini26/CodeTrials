"""Python verifier for the v4.8 cross-language golden vector."""

from __future__ import annotations

from typing import cast

from codetrials.exchange.common import hash_obj


def verify_golden_vector(value: object) -> bool:
    if not isinstance(value, dict):
        return False
    data = cast("dict[str, object]", value)
    payload = data.get("payload")
    expected = data.get("expected")
    if not isinstance(payload, dict) or not isinstance(expected, dict):
        return False
    expected_map = cast("dict[str, object]", expected)
    payload_map = cast("dict[str, object]", payload)
    return (
        data.get("artifact_type") == "codetrials-attestation-golden-vector"
        and data.get("schema_version") == "4.8"
        and hash_obj(payload_map) == data.get("payload_hash")
        and expected_map.get("valid") is True
        and expected_map.get("verdict") == "runtime_binding_verified"
    )
