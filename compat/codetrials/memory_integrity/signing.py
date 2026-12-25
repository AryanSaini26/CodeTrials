"""Offline verification resolver over the existing Exchange signing abstraction."""

from __future__ import annotations

from codetrials.exchange.signing import (
    FixtureProvider,
    SigningProvider,
    verifier_from_public_hex,
)


def offline_provider(material: dict[str, object]) -> SigningProvider | None:
    algorithm = str(material.get("algorithm", ""))
    if algorithm == "fixture":
        return FixtureProvider(key_id_value=str(material.get("key_id", "fixture-key")))
    public_key = material.get("public_key_hex")
    if algorithm == "ed25519" and isinstance(public_key, str):
        try:
            return verifier_from_public_hex(public_key)
        except ValueError:
            return None
    return None
