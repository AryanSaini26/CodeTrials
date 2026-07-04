# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 3: package manifest."""

from __future__ import annotations

from codetrials.skillchain.common import find_forbidden_keys
from codetrials.skillchain.manifest import build_manifest, manifest_from_dict, validate_manifest


def test_valid_manifest_roundtrip() -> None:
    manifest = build_manifest(name="billing-limits", package_type="workgraph_playbook",
                              source_kind="workgraph_playbook")
    assert manifest.package_id.startswith("ctpkg_")
    assert validate_manifest(manifest) == []
    assert manifest_from_dict(manifest.to_dict()).name == "billing-limits"
    assert find_forbidden_keys(manifest.to_dict()) == []


def test_invalid_version_and_type() -> None:
    manifest = build_manifest(name="Bad Name", version="1.0", package_type="nope",
                              source_kind="unknown", permission_categories=("evil",))
    errors = validate_manifest(manifest)
    assert any("name" in e for e in errors)
    assert any("version" in e for e in errors)
    assert any("package_type" in e for e in errors)
    assert any("permission" in e for e in errors)
