"""Tests for service and ownership mapping (Phase 5)."""

from __future__ import annotations

import json

from codetrials.release_assurance.service_map import build_service_map, explain_service_map

_PAYMENT_HEADER: dict[str, object] = {
    "routes_touched": ["payment", "payment", "api"],
    "sensitive_domains": ["payments"],
    "dependencies_changed": ["stripe"],
}
_MONOREPO_HEADER: dict[str, object] = {
    "routes_touched": ["auth", "admin", "api", "user_object"],
    "sensitive_domains": ["auth", "admin"],
    "dependencies_changed": [],
}


def test_payment_service_detected() -> None:
    smap = build_service_map(_PAYMENT_HEADER)
    categories = {s.category for s in smap.services}
    assert "payments" in categories
    payments = next(s for s in smap.services if s.category == "payments")
    assert payments.sensitive is True
    assert "stripe" in smap.dependencies


def test_owners_mapped() -> None:
    smap = build_service_map(_PAYMENT_HEADER)
    owners = {o.service_category: o.owner_category for o in smap.owners}
    assert owners["payments"] == "payments-team"
    assert all(o.owner_hash or o.owner_category == "unknown" for o in smap.owners)


def test_monorepo_multiple_services() -> None:
    smap = build_service_map(_MONOREPO_HEADER)
    categories = {s.category for s in smap.services}
    assert {"auth", "admin", "public_api", "user"} <= categories


def test_unknown_ownership_marked() -> None:
    smap = build_service_map({"routes_touched": ["weird"], "sensitive_domains": []})
    assert smap.unknown_ownership is True
    assert any(o.owner_category == "unknown" for o in smap.owners)


def test_public_safe_no_paths() -> None:
    blob = json.dumps(build_service_map(_PAYMENT_HEADER).to_dict())
    assert "/" not in blob
    for forbidden in ("file_path", "username", "email"):
        assert forbidden not in blob


def test_explain() -> None:
    text = explain_service_map(build_service_map(_PAYMENT_HEADER))
    assert "service `payments`" in text
    assert "payments-team" in text
