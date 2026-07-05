# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 5: least-privilege GitHub App manifest."""

from __future__ import annotations

import json

from codetrials.enterprise.common import find_forbidden_keys
from codetrials.enterprise.github_app import (
    LEAST_PRIVILEGE_PERMISSIONS,
    build_manifest,
    explain_permissions,
    is_valid_manifest,
    validate_manifest,
)


def test_manifest_is_least_privilege_and_valid() -> None:
    manifest = build_manifest()
    assert is_valid_manifest(manifest)
    assert manifest["public"] is False
    assert manifest["private_key_present"] is False
    perms = manifest["default_permissions"]
    assert perms["contents"] == "read"
    assert perms["pull_requests"] == "write"
    assert perms["checks"] == "write"
    assert "admin" not in perms.values()


def test_manifest_has_no_private_key() -> None:
    manifest = build_manifest()
    assert manifest["private_key_present"] is False
    assert "PRIVATE KEY" not in json.dumps(manifest)


def test_contents_write_is_rejected() -> None:
    manifest = build_manifest()
    manifest["default_permissions"] = {**LEAST_PRIVILEGE_PERMISSIONS, "contents": "write"}
    errors = validate_manifest(manifest)
    assert any("contents" in e for e in errors)


def test_private_key_material_rejected() -> None:
    manifest = build_manifest()
    manifest["pem"] = "-----BEGIN RSA PRIVATE KEY-----\nabc\n-----END RSA PRIVATE KEY-----"
    errors = validate_manifest(manifest)
    assert any("private key" in e.lower() for e in errors)


def test_explain_permissions_marks_write_scope() -> None:
    explanation = explain_permissions(build_manifest())
    assert explanation["least_privilege"] is True
    assert "pull_requests" in explanation["write_permissions"]
    assert "checks" in explanation["write_permissions"]
    assert "contents" in explanation["read_only_permissions"]


def test_manifest_and_explanation_are_privacy_safe() -> None:
    assert find_forbidden_keys(build_manifest()) == []
    assert find_forbidden_keys(explain_permissions(build_manifest())) == []
