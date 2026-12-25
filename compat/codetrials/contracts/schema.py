"""Versioned contract schema and validation (Trial 006).

Implements contract schema version 1.0. Supports JSON and YAML. In strict mode, unknown top-level
fields fail; unsupported schema versions fail clearly; invalid objective IDs fail. The schema is
source-free — scope is expressed as buckets and counts, never names, URLs, or identifiers.
"""

from __future__ import annotations

import re
from typing import cast

import yaml

from codetrials.contracts.common import find_forbidden_keys
from codetrials.contracts.privacy import find_raw_contract_keys
from codetrials.contracts.reasons import (
    EVIDENCE_ADAPTERS,
    FREQUENCIES,
    OBJECTIVE_STATUSES,
    SURFACES,
)

SCHEMA_VERSION = "1.0"

_TOP_LEVEL_FIELDS: frozenset[str] = frozenset({
    "version", "contract_id", "profile", "term", "scope", "objectives", "label"})
_TERM_FIELDS: frozenset[str] = frozenset({
    "start", "end", "review_frequency", "executive_review_frequency"})
_OBJECTIVE_FIELDS: frozenset[str] = frozenset({
    "id", "category", "description", "evidence_source", "evaluation", "frequency",
    "evidence_max_age_days", "target", "remediation_window_days", "required"})
_OBJECTIVE_ID = re.compile(r"^CT-[A-Z]+-\d{3}$")


def load_contract(text: str) -> object:
    """Parse a contract from YAML or JSON text."""
    try:
        return yaml.safe_load(text)
    except yaml.YAMLError:
        return None


def validate_contract(raw: object, *, strict: bool = True) -> dict[str, object]:
    """Validate a contract (dict or YAML/JSON text) against schema 1.0."""
    data: object = load_contract(raw) if isinstance(raw, str) else raw
    errors: list[str] = []
    if not isinstance(data, dict):
        return _result(False, ["contract is not a mapping"])
    mapping = cast("dict[str, object]", data)

    if str(mapping.get("version")) != SCHEMA_VERSION:
        return _result(False, [f"unsupported schema version (expected {SCHEMA_VERSION})"])
    if strict:
        unknown = set(mapping) - _TOP_LEVEL_FIELDS
        if unknown:
            errors.append(f"unknown top-level fields: {', '.join(sorted(unknown))}")
    if not mapping.get("profile"):
        errors.append("missing profile")

    errors.extend(_validate_term(mapping.get("term"), strict=strict))
    errors.extend(_validate_scope(mapping.get("scope")))
    errors.extend(_validate_objectives(mapping.get("objectives"), strict=strict))

    if find_raw_contract_keys(mapping):
        errors.append("raw/private keys present in contract")
    if find_forbidden_keys(mapping):
        errors.append("forbidden private fields present in contract")

    ok = not errors
    return _result(ok, errors)


def _validate_term(term: object, *, strict: bool) -> list[str]:
    errors: list[str] = []
    if not isinstance(term, dict):
        return ["missing or invalid term"]
    data = cast("dict[str, object]", term)
    if strict and (set(data) - _TERM_FIELDS):
        errors.append(f"unknown term fields: {', '.join(sorted(set(data) - _TERM_FIELDS))}")
    for field in ("start", "end"):
        if not data.get(field):
            errors.append(f"term missing {field}")
    freq = str(data.get("review_frequency", "monthly"))
    if freq not in FREQUENCIES:
        errors.append(f"invalid review_frequency: {freq}")
    return errors


def _validate_scope(scope: object) -> list[str]:
    if not isinstance(scope, dict):
        return ["missing or invalid scope"]
    data = cast("dict[str, object]", scope)
    surfaces = data.get("surfaces")
    errors: list[str] = []
    if not isinstance(surfaces, list) or not surfaces:
        errors.append("scope.surfaces must be a non-empty list")
    else:
        for surface in cast("list[object]", surfaces):
            if str(surface) not in SURFACES:
                errors.append(f"unknown surface: {surface}")
    return errors


def _validate_objectives(objectives: object, *, strict: bool) -> list[str]:
    if not isinstance(objectives, list) or not objectives:
        return ["objectives must be a non-empty list"]
    errors: list[str] = []
    seen: set[str] = set()
    for index, obj in enumerate(cast("list[object]", objectives)):
        if not isinstance(obj, dict):
            errors.append(f"objective[{index}] is not a mapping")
            continue
        data = cast("dict[str, object]", obj)
        oid = str(data.get("id", ""))
        if not _OBJECTIVE_ID.match(oid):
            errors.append(f"objective[{index}] invalid id: {oid or '(missing)'}")
        elif oid in seen:
            errors.append(f"duplicate objective id: {oid}")
        else:
            seen.add(oid)
        if strict and (set(data) - _OBJECTIVE_FIELDS):
            unknown = set(data) - _OBJECTIVE_FIELDS
            errors.append(f"objective {oid}: unknown fields {', '.join(sorted(unknown))}")
        if str(data.get("evidence_source", "")) not in EVIDENCE_ADAPTERS:
            errors.append(f"objective {oid}: unknown evidence_source")
        if not data.get("evaluation"):
            errors.append(f"objective {oid}: missing evaluation")
        target = str(data.get("target", "met"))
        if target not in OBJECTIVE_STATUSES:
            errors.append(f"objective {oid}: invalid target {target}")
    return errors


def _result(ok: bool, errors: list[str]) -> dict[str, object]:
    return {
        "valid": ok,
        "errors": errors,
        "reason_code": "CONTRACT_COMPILED" if ok else "CONTRACT_SCHEMA_INVALID",
    }
