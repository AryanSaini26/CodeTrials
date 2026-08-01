"""Deterministic authority lattice for persistent memory."""

from __future__ import annotations

from codetrials.memory_integrity.objects.types import AuthorityClass

# Domain-specific classes share levels where neither outranks the other. A minimum operation is
# deliberately conservative and returns the canonical lower-bound class for that level.
AUTHORITY_LEVEL: dict[AuthorityClass, int] = {
    AuthorityClass.PROHIBITED: 0,
    AuthorityClass.DISPUTED: 0,
    AuthorityClass.UNTRUSTED_OBSERVATION: 1,
    AuthorityClass.DERIVED_CLAIM: 1,
    AuthorityClass.AUTHENTICATED_OBSERVATION: 2,
    AuthorityClass.SOURCE_BOUND_STATEMENT: 3,
    AuthorityClass.HUMAN_ASSERTED_FACT: 4,
    AuthorityClass.SYSTEM_OF_RECORD_FACT: 5,
    AuthorityClass.CORROBORATED_CLAIM: 6,
    AuthorityClass.REVIEWED_PROCEDURE: 7,
    AuthorityClass.APPROVED_POLICY: 8,
    AuthorityClass.ACTION_ELIGIBLE_FACT: 9,
}

_LOWER_BOUND: dict[int, AuthorityClass] = {
    0: AuthorityClass.PROHIBITED,
    1: AuthorityClass.UNTRUSTED_OBSERVATION,
    2: AuthorityClass.AUTHENTICATED_OBSERVATION,
    3: AuthorityClass.SOURCE_BOUND_STATEMENT,
    4: AuthorityClass.HUMAN_ASSERTED_FACT,
    5: AuthorityClass.SYSTEM_OF_RECORD_FACT,
    6: AuthorityClass.CORROBORATED_CLAIM,
    7: AuthorityClass.REVIEWED_PROCEDURE,
    8: AuthorityClass.APPROVED_POLICY,
    9: AuthorityClass.ACTION_ELIGIBLE_FACT,
}


def authority_at_least(actual: AuthorityClass, required: AuthorityClass) -> bool:
    return AUTHORITY_LEVEL[actual] >= AUTHORITY_LEVEL[required]


def minimum_authority(authorities: tuple[AuthorityClass, ...]) -> AuthorityClass:
    if not authorities:
        raise ValueError("authority propagation requires at least one dependency")
    return _LOWER_BOUND[min(AUTHORITY_LEVEL[item] for item in authorities)]
