"""Tests for safe seed data and personas (Phase 8). Fake tokens only."""

from __future__ import annotations

from codetrials.appsec_twin.seed import (
    PERSONAS,
    build_personas,
    generate_seed,
    get_persona,
)


def test_personas_present() -> None:
    names = {p.persona_id for p in build_personas()}
    assert {"anonymous", "user_a", "user_b", "admin", "service_account",
            "attacker_fixture"} <= names
    assert set(PERSONAS) == names


def test_anonymous_has_no_token() -> None:
    anon = get_persona("anonymous")
    assert anon is not None and anon.token_hash == ""


def test_user_personas_have_token_hash() -> None:
    a = get_persona("user_a")
    b = get_persona("user_b")
    assert a and b
    assert a.token_hash and b.token_hash
    assert a.token_hash != b.token_hash


def test_seed_generated() -> None:
    seed = generate_seed("basic-saas")
    assert seed.object_count == 4
    assert len(seed.personas) == len(PERSONAS)


def test_public_artifacts_exclude_raw_tokens() -> None:
    seed = generate_seed("basic-saas")
    public = str(seed.to_public_dict())
    assert "faketoken-" not in public  # only hashes are public
    # The private mapping is local-only and clearly fake.
    private = seed.private_tokens()
    assert all(v == "" or v.startswith("faketoken-") for v in private.values())


def test_user_a_owns_object() -> None:
    a = get_persona("user_a")
    assert a is not None and a.owns_object_ref is not None
