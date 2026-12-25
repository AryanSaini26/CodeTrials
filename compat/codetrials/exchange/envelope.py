"""Assurance Envelope v2 — a type-bound signed envelope (v4.3, Trial 008).

A DSSE-shaped envelope wraps a source-free payload with its **payload type** included in the signed
message, so a Decision Receipt can never be verified as an Assurance Passport (type confusion
fails). Serialization is deterministic; the payload is base64 of the canonical JSON. Signing goes
through the :mod:`codetrials.exchange.signing` provider interface, so the same envelope works for
HMAC (v4.2 compatibility) and Ed25519 (cross-organization public-key trust). Unknown envelope
versions or unknown critical fields fail closed.
"""

from __future__ import annotations

import base64
import json
from typing import cast

from codetrials.exchange.signing import ALLOWED_ALGORITHMS, SigningProvider

ENVELOPE_VERSION = "2"

# One payload type per semantically distinct artifact. Never reuse a type across artifacts.
PAYLOAD_TYPES: frozenset[str] = frozenset({
    "assurance_passport",
    "decision_receipt",
    "revocation_statement",
    "evidence_manifest",
    "pilot_result",
})

# Fields the envelope always carries; anything else at the top level is an unknown critical field.
_ENVELOPE_KEYS: frozenset[str] = frozenset({
    "envelope_version", "payload_type", "payload_b64", "algorithm", "key_id", "signature"})


def _signed_message(
    *, payload_type: str, payload_b64: str, algorithm: str, key_id: str,
) -> dict[str, object]:
    # The payload TYPE participates in signing so type confusion is detectable.
    return {
        "envelope_version": ENVELOPE_VERSION,
        "payload_type": payload_type,
        "payload_b64": payload_b64,
        "algorithm": algorithm,
        "key_id": key_id,
    }


def wrap(payload_type: str, payload: object, provider: SigningProvider) -> dict[str, object]:
    """Wrap ``payload`` of ``payload_type`` into a signed Envelope v2. Fails closed."""
    if payload_type not in PAYLOAD_TYPES:
        raise ValueError(f"unknown envelope payload type: {payload_type}")
    algorithm = provider.algorithm()
    if algorithm not in ALLOWED_ALGORITHMS:
        raise ValueError(f"algorithm not on allowlist: {algorithm}")
    body = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    payload_b64 = base64.b64encode(body).decode("ascii")
    key_id = provider.key_id()
    signature = provider.sign(_signed_message(
        payload_type=payload_type, payload_b64=payload_b64, algorithm=algorithm, key_id=key_id))
    return {
        "envelope_version": ENVELOPE_VERSION,
        "payload_type": payload_type,
        "payload_b64": payload_b64,
        "algorithm": algorithm,
        "key_id": key_id,
        "signature": signature,
    }


def is_envelope(obj: object) -> bool:
    """Whether ``obj`` looks like an Envelope v2 (vs. a legacy inline-signature artifact)."""
    if not isinstance(obj, dict):
        return False
    data = cast("dict[str, object]", obj)
    return data.get("envelope_version") == ENVELOPE_VERSION and "payload_b64" in data


def verify_envelope(envelope: object, provider: SigningProvider) -> bool:
    """Verify an envelope's signature with a resolved provider. Fails closed on any anomaly."""
    if not isinstance(envelope, dict):
        return False
    data = cast("dict[str, object]", envelope)
    if data.get("envelope_version") != ENVELOPE_VERSION:
        return False
    if set(data) - _ENVELOPE_KEYS:  # unknown critical fields
        return False
    payload_type = str(data.get("payload_type", ""))
    algorithm = str(data.get("algorithm", ""))
    key_id = str(data.get("key_id", ""))
    signature = data.get("signature")
    payload_b64 = str(data.get("payload_b64", ""))
    if payload_type not in PAYLOAD_TYPES or algorithm not in ALLOWED_ALGORITHMS:
        return False
    if not isinstance(signature, str):
        return False
    if provider.algorithm() != algorithm or provider.key_id() != key_id:
        return False
    message = _signed_message(
        payload_type=payload_type, payload_b64=payload_b64, algorithm=algorithm, key_id=key_id)
    return provider.verify(message, signature)


def payload_of(envelope: object, *, expected_type: str) -> dict[str, object] | None:
    """Decode an envelope payload, requiring the exact ``expected_type`` (no signature check)."""
    if not is_envelope(envelope):
        return None
    data = cast("dict[str, object]", envelope)
    if data.get("payload_type") != expected_type:
        return None
    try:
        body = base64.b64decode(str(data.get("payload_b64", "")), validate=True)
        decoded: object = json.loads(body.decode("utf-8"))
    except (ValueError, json.JSONDecodeError):
        return None
    if not isinstance(decoded, dict):
        return None
    return cast("dict[str, object]", decoded)


def open_verified(
    envelope: object, provider: SigningProvider, *, expected_type: str,
) -> dict[str, object] | None:
    """Verify the envelope signature and type, then return the decoded payload, else ``None``."""
    if not verify_envelope(envelope, provider):
        return None
    return payload_of(envelope, expected_type=expected_type)
