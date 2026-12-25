"""Minimal, dependency-free OIDC ID-token verification (HS256) for local/beta.

This validates a signed JWT against a shared client secret — enough to exercise
OIDC login in local dev with a mock provider or a fixture, without network calls
or extra dependencies. Production deployments would swap in a real JWKS verifier.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
from dataclasses import dataclass
from typing import cast


class OIDCError(RuntimeError):
    """Raised when an ID token is missing, malformed, or fails verification."""


@dataclass(frozen=True, slots=True)
class Identity:
    subject: str
    email: str
    domain: str
    issuer: str


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(segment: str) -> bytes:
    padding = "=" * (-len(segment) % 4)
    return base64.urlsafe_b64decode(segment + padding)


def make_mock_id_token(
    secret: str,
    *,
    subject: str,
    email: str,
    issuer: str = "https://mock-oidc.test",
    expires_in: int = 3600,
) -> str:
    """Create a signed HS256 ID token for tests and local development."""
    header = {"alg": "HS256", "typ": "JWT"}
    now = int(time.time())
    payload = {
        "sub": subject,
        "email": email,
        "iss": issuer,
        "iat": now,
        "exp": now + expires_in,
    }
    signing_input = (
        _b64url_encode(json.dumps(header).encode("utf-8"))
        + "."
        + _b64url_encode(json.dumps(payload).encode("utf-8"))
    )
    signature = hmac.new(
        secret.encode("utf-8"), signing_input.encode("ascii"), hashlib.sha256
    ).digest()
    return signing_input + "." + _b64url_encode(signature)


def verify_id_token(token: str, secret: str, *, issuer: str | None = None) -> Identity:
    """Verify an HS256 ID token and return the mapped identity."""
    parts = token.split(".")
    if len(parts) != 3:
        raise OIDCError("malformed token")
    signing_input = f"{parts[0]}.{parts[1]}"
    expected = hmac.new(
        secret.encode("utf-8"), signing_input.encode("ascii"), hashlib.sha256
    ).digest()
    try:
        actual = _b64url_decode(parts[2])
    except ValueError as error:  # binascii.Error subclasses ValueError
        raise OIDCError("invalid signature encoding") from error
    if not hmac.compare_digest(expected, actual):
        raise OIDCError("signature verification failed")
    try:
        claims = cast("dict[str, object]", json.loads(_b64url_decode(parts[1])))
    except (ValueError, json.JSONDecodeError) as error:
        raise OIDCError("invalid claims") from error
    exp = claims.get("exp")
    if isinstance(exp, int) and exp < int(time.time()):
        raise OIDCError("token expired")
    iss = str(claims.get("iss", ""))
    if issuer is not None and iss != issuer:
        raise OIDCError("issuer mismatch")
    email = str(claims.get("email", ""))
    if "@" not in email:
        raise OIDCError("token has no email claim")
    return Identity(
        subject=str(claims.get("sub", "")),
        email=email,
        domain=email.split("@", 1)[1].lower(),
        issuer=iss,
    )


def map_membership(identity: Identity, allowed_domains: list[str]) -> str:
    """Map an identity's email domain to an org role.

    Returns ``viewer`` for an allowed domain and raises if the domain is not
    allowed, so unauthorized users cannot access org reports.
    """
    if allowed_domains and identity.domain not in [d.lower() for d in allowed_domains]:
        raise OIDCError(
            f"domain {identity.domain!r} is not in the allowed domains"
        )
    return "viewer"
