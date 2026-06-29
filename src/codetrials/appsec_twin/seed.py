"""Safe seed data and validation personas.

Generates fake local seed data and personas (anonymous/user_a/user_b/admin/service_account/
attacker_fixture) with **fake** local-only tokens for auth and object-level validation. No
production data or real secrets are ever used. Public artifacts carry the persona category
and a token *hash* — never the raw token.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import UTC, datetime

PERSONAS: tuple[str, ...] = (
    "anonymous", "user_a", "user_b", "admin", "service_account", "attacker_fixture",
)

PROFILES: tuple[str, ...] = ("basic-saas", "minimal")


@dataclass(frozen=True, slots=True)
class Persona:
    persona_id: str
    category: str  # anonymous | user | admin | service_account | attacker
    role: str
    token_hash: str  # hash of the fake token; raw token is local-only
    owns_object_ref: str | None = None

    def to_public_dict(self) -> dict[str, object]:
        return {
            "persona_id": self.persona_id,
            "category": self.category,
            "role": self.role,
            "token_hash": self.token_hash,
            "owns_object_ref": self.owns_object_ref,
        }


def _fake_token(persona: str) -> str:
    # Clearly-fake, deterministic, local-only token. Never a real credential.
    return f"faketoken-{persona}-{hashlib.sha256(persona.encode()).hexdigest()[:16]}"


def _category(persona: str) -> str:
    if persona == "anonymous":
        return "anonymous"
    if persona == "admin":
        return "admin"
    if persona == "service_account":
        return "service_account"
    if persona == "attacker_fixture":
        return "attacker"
    return "user"


def build_personas() -> list[Persona]:
    personas: list[Persona] = []
    for name in PERSONAS:
        token = "" if name == "anonymous" else _fake_token(name)
        token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest() if token else ""
        owns = "obj_user_a_doc" if name == "user_a" else None
        personas.append(Persona(name, _category(name), _category(name), token_hash, owns))
    return personas


def _fake_token_for(persona: str) -> str:
    return "" if persona == "anonymous" else _fake_token(persona)


@dataclass(frozen=True, slots=True)
class SeedData:
    seed_id: str
    profile: str
    personas: tuple[Persona, ...]
    object_count: int
    created_at: str

    def to_public_dict(self) -> dict[str, object]:
        return {
            "seed_id": self.seed_id,
            "profile": self.profile,
            "personas": [p.to_public_dict() for p in self.personas],
            "object_count": self.object_count,
            "created_at": self.created_at,
        }

    def private_tokens(self) -> dict[str, str]:
        """Local-only mapping of persona -> fake token (never public)."""
        return {p.persona_id: _fake_token_for(p.persona_id) for p in self.personas}


def generate_seed(profile: str = "basic-saas") -> SeedData:
    if profile not in PROFILES:
        profile = "basic-saas"
    personas = tuple(build_personas())
    object_count = 4 if profile == "basic-saas" else 1
    return SeedData(
        seed_id=f"ctseed_{hashlib.sha256(profile.encode()).hexdigest()[:10]}",
        profile=profile, personas=personas, object_count=object_count,
        created_at=datetime.now(UTC).isoformat(),
    )


def get_persona(name: str) -> Persona | None:
    return next((p for p in build_personas() if p.persona_id == name), None)
