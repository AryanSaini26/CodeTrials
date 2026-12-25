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
from typing import Literal, Protocol, runtime_checkable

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


@runtime_checkable
class GcpKmsTransport(Protocol):
    """Transport seam for Google Cloud KMS signing; tests use a local mock transport."""

    def sign(self, *, key_resource: str, key_version: str, payload: bytes) -> bytes: ...
    def public_key(self, *, key_resource: str, key_version: str) -> bytes: ...
    def health(self, *, key_resource: str, key_version: str) -> bool: ...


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
class GcpKmsProvider:
    """Provider-neutral managed Ed25519 signing backed by Google Cloud KMS.

    The provider never exports or stores private key material. It asks the transport to sign and
    retrieves only public verification material. In tests, ``MockGcpKmsTransport`` provides the
    same boundary without network calls.
    """

    key_resource: str
    key_version: str
    transport: GcpKmsTransport

    def algorithm(self) -> str:
        return "ed25519"

    def key_id(self) -> str:
        return key_id_for_public(self.public_key(), algorithm="gcp-kms-ed25519")

    def sign(self, payload: object) -> str:
        return self.transport.sign(
            key_resource=self.key_resource,
            key_version=self.key_version,
            payload=_payload_bytes(payload),
        ).hex()

    def verify(self, payload: object, signature: str) -> bool:
        try:
            sig = bytes.fromhex(signature)
        except ValueError:
            return False
        return ed25519_ref.verify(sig, _payload_bytes(payload), self.public_key())

    def public_material(self) -> dict[str, object]:
        public = self.public_key()
        return {
            "algorithm": self.algorithm(),
            "key_id": self.key_id(),
            "key_provider": "google_cloud_kms",
            "key_resource_hash": "sha256:" + hashlib.sha256(self.key_resource.encode()).hexdigest(),
            "key_version": self.key_version,
            "public_key_hex": public.hex(),
            "public_key_fingerprint": public_key_fingerprint(public),
            "independently_verifiable": True,
            "provisioning": "managed",
        }

    def describe(self) -> str:
        return (
            "Google Cloud KMS managed Ed25519 signing; private keys are not exported; "
            "offline verification uses retrieved public key material"
        )

    def independently_verifiable(self) -> bool:
        return True

    def health(self) -> bool:
        return self.transport.health(key_resource=self.key_resource, key_version=self.key_version)

    def public_key(self) -> bytes:
        public = self.transport.public_key(
            key_resource=self.key_resource,
            key_version=self.key_version,
        )
        if len(public) != 32:
            raise ValueError("managed Ed25519 public key must be 32 bytes")
        return public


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


@dataclass(frozen=True, slots=True)
class MockGcpKmsTransport:
    """Local test transport that keeps private signing material behind the KMS seam."""

    seed: bytes
    healthy: bool = True

    def sign(self, *, key_resource: str, key_version: str, payload: bytes) -> bytes:
        del key_resource, key_version
        if not self.healthy:
            raise ValueError("mock GCP KMS transport is unhealthy")
        return ed25519_ref.sign(payload, self.seed, ed25519_ref.publickey(self.seed))

    def public_key(self, *, key_resource: str, key_version: str) -> bytes:
        del key_resource, key_version
        return ed25519_ref.publickey(self.seed)

    def health(self, *, key_resource: str, key_version: str) -> bool:
        del key_resource, key_version
        return self.healthy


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


SigningMode = Literal["development", "fixture", "production"]


@dataclass(frozen=True, slots=True)
class SigningModeDecision:
    """Source-free signing mode validation result."""

    allowed: bool
    mode: SigningMode
    algorithm: str
    key_id: str
    reason_codes: tuple[str, ...]

    def to_public_dict(self) -> dict[str, object]:
        return {
            "schema_version": "4.4.1",
            "allowed": self.allowed,
            "mode": self.mode,
            "algorithm": self.algorithm,
            "key_id": self.key_id,
            "reason_codes": list(self.reason_codes),
        }


def validate_signer_for_mode(
    provider: SigningProvider,
    *,
    mode: SigningMode,
) -> SigningModeDecision:
    """Fail closed when a development or fixture signer is used for production pilot mode."""

    material = provider.public_material()
    provisioning = str(material.get("provisioning", "unknown"))
    reason_codes: list[str] = []
    if not is_supported_algorithm(provider.algorithm()):
        reason_codes.append("SIGNING_ALGORITHM_UNSUPPORTED")
    if mode == "production":
        if not provider.independently_verifiable():
            reason_codes.append("PRODUCTION_SIGNER_MUST_BE_INDEPENDENTLY_VERIFIABLE")
        if provider.algorithm() == "fixture" or isinstance(provider, FixtureProvider):
            reason_codes.append("PRODUCTION_REFUSES_FIXTURE_SIGNER")
        if isinstance(provider, HmacProvider):
            reason_codes.append("PRODUCTION_REFUSES_SHARED_SECRET_SIGNER")
        if isinstance(provider, Ed25519Provider) and provisioning == "development":
            reason_codes.append("PRODUCTION_REFUSES_DEVELOPMENT_SIGNER")
        if provisioning != "managed":
            reason_codes.append("PRODUCTION_SIGNER_MUST_BE_MANAGED")
        health = getattr(provider, "health", None)
        if callable(health) and health() is not True:
            reason_codes.append("PRODUCTION_MANAGED_SIGNER_HEALTH_CHECK_FAILED")
    allowed = not reason_codes
    if allowed:
        reason_codes.append("SIGNER_ALLOWED_FOR_MODE")
    return SigningModeDecision(
        allowed=allowed,
        mode=mode,
        algorithm=provider.algorithm(),
        key_id=provider.key_id(),
        reason_codes=tuple(reason_codes),
    )
