"""Signing-provider interface for the Agent Trust Exchange (v4.3, Trials 006-007).

v4.2 signs every artifact with a shared HMAC secret, so "issuer" and "relying party" are the same
trust domain. v4.3 needs *cross-organization* trust: a vendor signs with a private key and an
enterprise verifies with only the public key, no shared secret. This module introduces one signing
abstraction so public-key logic is not threaded through the exchange package. Providers:

- ``HmacProvider`` — wraps the existing shared-secret signing (not independently verifiable).
- ``Ed25519Provider`` — public-key signing via the vendored RFC 8032 reference (independently
  verifiable). Development key generation is clearly labelled non-production.
- ``FixtureProvider`` — deterministic, for tests and demos.

An explicit algorithm allowlist is enforced everywhere; unknown algorithms fail closed. Private key
material is never serialized into managed public artifacts.
"""

from __future__ import annotations

import hashlib
import os
import stat
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol, runtime_checkable

from codetrials.exchange import ed25519_ref
from codetrials.exchange.common import canonical

# Every algorithm the exchange will sign with or verify. Unknown algorithms fail closed.
ALLOWED_ALGORITHMS: frozenset[str] = frozenset({"codetrials-hmac", "ed25519", "fixture"})

# Algorithms whose signatures a third party can verify with public material alone.
_INDEPENDENTLY_VERIFIABLE: frozenset[str] = frozenset({"ed25519"})


@runtime_checkable
class SigningProvider(Protocol):
    """A uniform signing/verification surface over HMAC, Ed25519, and fixtures."""

    def algorithm(self) -> str: ...
    def key_id(self) -> str: ...
    def sign(self, payload: object) -> str: ...
    def verify(self, payload: object, signature: str) -> bool: ...
    def public_material(self) -> dict[str, object]: ...
    def describe(self) -> str: ...
    def independently_verifiable(self) -> bool: ...


def _payload_bytes(payload: object) -> bytes:
    return canonical(payload).encode("utf-8")


def key_id_for_public(public_key: bytes, *, algorithm: str = "ed25519") -> str:
    """Stable key id derived from the public key (never from private material)."""
    digest = hashlib.sha256(public_key).hexdigest()[:16]
    return f"{algorithm}:{digest}"


def public_key_fingerprint(public_key: bytes) -> str:
    """A source-free public-key fingerprint (sha256 hex)."""
    return "sha256:" + hashlib.sha256(public_key).hexdigest()


@dataclass(frozen=True, slots=True)
class HmacProvider:
    """Shared-secret signing that reuses the existing gateway HMAC helpers."""

    key_id_value: str = "codetrials-hmac"

    def algorithm(self) -> str:
        return "codetrials-hmac"

    def key_id(self) -> str:
        return self.key_id_value

    def sign(self, payload: object) -> str:
        from codetrials.exchange.common import sign_canonical

        return sign_canonical(payload)

    def verify(self, payload: object, signature: str) -> bool:
        from codetrials.exchange.common import verify_signature

        return verify_signature(payload, signature)

    def public_material(self) -> dict[str, object]:
        return {"algorithm": self.algorithm(), "key_id": self.key_id(),
                "independently_verifiable": False}

    def describe(self) -> str:
        return "shared-secret HMAC (not independently verifiable across organizations)"

    def independently_verifiable(self) -> bool:
        return False


@dataclass(frozen=True, slots=True)
class Ed25519Provider:
    """Public-key signing via the vendored RFC 8032 reference (dev/pilot signing only).

    A signer holds ``seed`` (private) and ``public_key``; a verify-only provider has ``seed=None``.
    """

    public_key: bytes
    seed: bytes | None = None

    def algorithm(self) -> str:
        return "ed25519"

    def key_id(self) -> str:
        return key_id_for_public(self.public_key)

    def sign(self, payload: object) -> str:
        if self.seed is None:
            raise ValueError("Ed25519Provider has no private seed; it can only verify")
        return ed25519_ref.sign(_payload_bytes(payload), self.seed, self.public_key).hex()

    def verify(self, payload: object, signature: str) -> bool:
        try:
            sig = bytes.fromhex(signature)
        except ValueError:
            return False
        return ed25519_ref.verify(sig, _payload_bytes(payload), self.public_key)

    def public_material(self) -> dict[str, object]:
        return {
            "algorithm": self.algorithm(),
            "key_id": self.key_id(),
            "public_key_hex": self.public_key.hex(),
            "public_key_fingerprint": public_key_fingerprint(self.public_key),
            "independently_verifiable": True,
            "provisioning": "development",
        }

    def describe(self) -> str:
        return ("Ed25519 public-key signing (RFC 8032 reference; development/pilot, not "
                "constant-time; independently verifiable with the public key)")

    def independently_verifiable(self) -> bool:
        return True

    def verifier_only(self) -> Ed25519Provider:
        """Return a copy that can verify but not sign (drops the private seed)."""
        return Ed25519Provider(public_key=self.public_key, seed=None)


@dataclass(frozen=True, slots=True)
class FixtureProvider:
    """Deterministic non-cryptographic provider for tests and demos."""

    key_id_value: str = "fixture-key"

    def algorithm(self) -> str:
        return "fixture"

    def key_id(self) -> str:
        return self.key_id_value

    def sign(self, payload: object) -> str:
        return "fixture:" + hashlib.sha256(_payload_bytes(payload)).hexdigest()

    def verify(self, payload: object, signature: str) -> bool:
        return signature == self.sign(payload)

    def public_material(self) -> dict[str, object]:
        return {"algorithm": self.algorithm(), "key_id": self.key_id(),
                "independently_verifiable": False}

    def describe(self) -> str:
        return "deterministic fixture signing (tests/demos only)"

    def independently_verifiable(self) -> bool:
        return False


def generate_dev_keypair(seed: bytes | None = None) -> tuple[bytes, bytes]:
    """Generate a **development, non-production** Ed25519 keypair as ``(seed, public_key)``."""
    seed = seed if seed is not None else os.urandom(32)
    if len(seed) != 32:
        raise ValueError("Ed25519 seed must be 32 bytes")
    return seed, ed25519_ref.publickey(seed)


def dev_signer(seed: bytes | None = None) -> Ed25519Provider:
    """Return a development Ed25519 signer (labelled non-production)."""
    private, public = generate_dev_keypair(seed)
    return Ed25519Provider(public_key=public, seed=private)


def verifier_from_public_hex(public_key_hex: str) -> Ed25519Provider:
    """Return a verify-only Ed25519 provider from a hex public key."""
    public = bytes.fromhex(public_key_hex)
    if len(public) != 32:
        raise ValueError("Ed25519 public key must be 32 bytes")
    return Ed25519Provider(public_key=public, seed=None)


def load_signer_from_env(env_var: str) -> Ed25519Provider:
    """Load an Ed25519 signer whose private-seed path is named by ``env_var``.

    The environment variable holds a *path*, never the key itself. World-readable/writable key files
    are refused where the filesystem exposes permission bits. Development/pilot use only.
    """
    raw_path = os.environ.get(env_var)
    if not raw_path:
        raise ValueError(f"environment variable {env_var} is not set")
    path = Path(raw_path)
    if not path.is_file():
        raise ValueError(f"{env_var} does not point to a readable key file")
    _reject_insecure_permissions(path)
    seed = bytes.fromhex(path.read_text(encoding="utf-8").strip())
    private, public = generate_dev_keypair(seed)
    return Ed25519Provider(public_key=public, seed=private)


def _reject_insecure_permissions(path: Path) -> None:
    try:
        mode = path.stat().st_mode
    except OSError:
        return
    if mode & (stat.S_IRWXG | stat.S_IRWXO):
        raise ValueError(f"{path} is group/other-accessible; refusing to load a private key")


def is_supported_algorithm(algorithm: str) -> bool:
    return algorithm in ALLOWED_ALGORITHMS


def independently_verifiable_algorithm(algorithm: str) -> bool:
    return algorithm in _INDEPENDENTLY_VERIFIABLE
