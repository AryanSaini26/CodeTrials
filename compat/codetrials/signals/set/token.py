"""Security Event Token construction, signing, and verification (v4.4, Trials 017-019).

Builds RFC 8417-shaped Security Event Token claims (``iss``/``aud``/``iat``/``jti``/``events``, a
subject identifier, a transaction hash, and an explicit token type ``secevent+jwt``) from an Agent
Assurance Event, and signs/verifies them through the **v4.3 signing-provider interface** — no new
cryptography. The compact token is ``base64url(header).base64url(claims).<provider-signature>``; the
signature covers both the header and the claims, so header or claim tampering fails. Receiver
verification enforces the algorithm allowlist, token type, issuer, audience, key id, time, and
``jti`` replay (via the reused v4.3 replay ledger). Unsigned production events are rejected.
"""

from __future__ import annotations

import base64
import json
from dataclasses import dataclass, field
from typing import cast

from codetrials.exchange.replay import ReplayLedger
from codetrials.exchange.signing import ALLOWED_ALGORITHMS, SigningProvider
from codetrials.signals.events.registry import event_type

TOKEN_TYPE = "secevent+jwt"
SET_SCHEMA_VERSION = "1.0"


def _empty_dict() -> dict[str, object]:
    return {}


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(text: str) -> bytes:
    padding = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode(text + padding)


def build_claims(
    event_payload: dict[str, object], *, issuer: str, audience: str, jti: str,
    issued_at_epoch: int, transaction_hash: str = "",
) -> dict[str, object]:
    """Build RFC 8417 SET claims wrapping one Agent Assurance Event (source-free)."""
    event_name = str(event_payload.get("event_type", "unknown"))
    entry = event_type(event_name)
    event_uri = entry.uri if entry else event_name
    subject = event_payload.get("subject")
    return {
        "iss": issuer,
        "aud": audience,
        "iat": issued_at_epoch,
        "jti": jti,
        "txn": transaction_hash,
        "sub_id": subject if isinstance(subject, dict) else {},
        "events": {event_uri: event_payload},
    }


def _header(algorithm: str, key_id: str) -> dict[str, object]:
    return {"typ": TOKEN_TYPE, "alg": algorithm, "kid": key_id}


def sign_set(claims: dict[str, object], provider: SigningProvider) -> str:
    """Sign SET claims into a compact token. Fails closed on a non-allowlisted algorithm."""
    algorithm = provider.algorithm()
    if algorithm not in ALLOWED_ALGORITHMS:
        raise ValueError(f"algorithm not on allowlist: {algorithm}")
    header = _header(algorithm, provider.key_id())
    header_b64 = _b64url(json.dumps(header, sort_keys=True, separators=(",", ":")).encode("utf-8"))
    claims_b64 = _b64url(json.dumps(claims, sort_keys=True, separators=(",", ":")).encode("utf-8"))
    signature = provider.sign({"protected": header_b64, "payload": claims_b64})
    return f"{header_b64}.{claims_b64}.{signature}"


@dataclass(frozen=True, slots=True)
class SetParts:
    header: dict[str, object]
    claims: dict[str, object]
    header_b64: str
    claims_b64: str
    signature: str


def parse_set(token: object) -> SetParts | None:
    """Parse a compact SET without verifying it (returns ``None`` on malformed input)."""
    if not isinstance(token, str) or token.count(".") != 2:
        return None
    header_b64, claims_b64, signature = token.split(".")
    try:
        header = json.loads(_b64url_decode(header_b64))
        claims = json.loads(_b64url_decode(claims_b64))
    except (ValueError, json.JSONDecodeError):
        return None
    if not isinstance(header, dict) or not isinstance(claims, dict):
        return None
    return SetParts(
        header=cast("dict[str, object]", header), claims=cast("dict[str, object]", claims),
        header_b64=header_b64, claims_b64=claims_b64, signature=signature)


@dataclass(frozen=True, slots=True)
class SetVerification:
    ok: bool
    reason_codes: tuple[str, ...] = field(default_factory=tuple)
    claims: dict[str, object] = field(default_factory=_empty_dict)
    event: dict[str, object] = field(default_factory=_empty_dict)

    @property
    def status(self) -> str:
        return "verified" if self.ok else "rejected"


def verify_set(
    token: object,
    provider: SigningProvider,
    *,
    audience: str,
    issuer: str,
    now_epoch: int,
    max_skew_seconds: int = 120,
    max_age_seconds: int = 86_400,
    supported_events: tuple[str, ...] = (),
    replay_ledger: ReplayLedger | None = None,
) -> SetVerification:
    """Verify a SET independently (public key only for Ed25519). Fails closed."""
    parts = parse_set(token)
    if parts is None:
        return SetVerification(False, ("SIGNAL_EVENT_MALFORMED",))
    header, claims = parts.header, parts.claims

    if header.get("typ") != TOKEN_TYPE:
        return SetVerification(False, ("SIGNAL_TOKEN_TYPE_INVALID",))
    algorithm = str(header.get("alg", ""))
    if algorithm not in ALLOWED_ALGORITHMS or provider.algorithm() != algorithm:
        return SetVerification(False, ("SIGNAL_ALGORITHM_UNSUPPORTED",))
    if str(header.get("kid", "")) != provider.key_id():
        return SetVerification(False, ("SIGNAL_KEY_UNKNOWN",))

    if not provider.verify({"protected": parts.header_b64, "payload": parts.claims_b64},
                           parts.signature):
        return SetVerification(False, ("SIGNAL_SIGNATURE_INVALID",))

    if str(claims.get("iss", "")) != issuer:
        return SetVerification(False, ("SIGNAL_ISSUER_UNKNOWN",), claims)
    if str(claims.get("aud", "")) != audience:
        return SetVerification(False, ("SIGNAL_AUDIENCE_MISMATCH",), claims)

    iat = claims.get("iat")
    iat_int = iat if isinstance(iat, int) and not isinstance(iat, bool) else -1
    if iat_int < 0:
        return SetVerification(False, ("SIGNAL_EVENT_MALFORMED",), claims)
    if iat_int > now_epoch + max_skew_seconds:
        return SetVerification(False, ("SIGNAL_EVENT_FUTURE",), claims)
    if iat_int < now_epoch - max_age_seconds:
        return SetVerification(False, ("SIGNAL_EVENT_EXPIRED",), claims)

    event = _single_event(claims)
    event_name = str(event.get("event_type", "")) if event else ""
    if supported_events and event_name and event_name not in supported_events:
        return SetVerification(False, ("SIGNAL_EVENT_UNSUPPORTED",), claims, event)

    # Subject consistency between the SET sub_id and the event subject.
    if not _subject_consistent(claims, event):
        return SetVerification(False, ("SIGNAL_SUBJECT_MISMATCH",), claims, event)

    jti = str(claims.get("jti", ""))
    if replay_ledger is not None and jti and not replay_ledger.consume(jti, max_use=1):
        return SetVerification(False, ("SIGNAL_REPLAY_DETECTED",), claims, event)

    return SetVerification(True, ("SIGNAL_EVENT_VERIFIED",), claims, event)


def _single_event(claims: dict[str, object]) -> dict[str, object]:
    events = claims.get("events")
    if isinstance(events, dict) and events:
        first = next(iter(cast("dict[str, object]", events).values()))
        if isinstance(first, dict):
            return cast("dict[str, object]", first)
    return {}


def _subject_consistent(claims: dict[str, object], event: dict[str, object]) -> bool:
    sub_id = claims.get("sub_id")
    event_subject = event.get("subject")
    if not isinstance(sub_id, dict) or not isinstance(event_subject, dict):
        return not event  # no event to compare against
    sid = cast("dict[str, object]", sub_id)
    esub = cast("dict[str, object]", event_subject)
    return sid.get("subject_agent_hash") == esub.get("subject_agent_hash")
