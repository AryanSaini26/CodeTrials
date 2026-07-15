# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false, reportOperatorIssue=false
"""Batch 11: Security review package."""

from __future__ import annotations

from pathlib import Path

from codetrials.pilot_appliance import security_review as sr
from codetrials.pilot_appliance.privacy import (
    assert_pilot_public_artifact,
    check_public_artifact_tree,
)

_EXPECTED = (
    "README.md", "architecture-overview.md", "data-handling.md", "source-free-privacy-model.md",
    "no-source-code-policy.md", "no-raw-prompt-log-diff-policy.md", "local-deployment-model.md",
    "secrets-handling.md", "retention-deletion-policy.md", "github-permissions.md",
    "webhook-verification.md", "mcp-handling.md", "ci-handling.md", "scanner-evidence-handling.md",
    "proof-model.md", "threat-model.md", "subprocessor-none-local-mode.md", "faq.md",
    "security-review-checklist.md")


def test_package_written_and_complete(tmp_path: Path) -> None:
    out = tmp_path / "security-review-package"
    sr.write_package(out)
    for name in _EXPECTED:
        assert (out / name).is_file(), name
    assert (out / "manifest.json").is_file()


def test_package_is_source_free(tmp_path: Path) -> None:
    out = tmp_path / "pkg"
    sr.write_package(out)
    check = check_public_artifact_tree(out)
    assert check.status == "passed", [v.to_public_dict() for v in check.violations]


def test_no_fake_compliance_or_certification_claims(tmp_path: Path) -> None:
    out = tmp_path / "pkg"
    sr.write_package(out)
    for path in out.glob("*.md"):
        lowered = path.read_text(encoding="utf-8").lower()
        for banned in ("soc 2 certified", "iso certified", "guaranteed compliance",
                       "trusted by", "fortune 500", "roi of"):
            assert banned not in lowered, (path.name, banned)


def test_manifest_source_free() -> None:
    manifest = sr.build_package_manifest()
    assert manifest["document_count"] >= 18
    assert manifest["security_review_package_hash"]
    assert_pilot_public_artifact(manifest, source="manifest.json")


def test_least_privilege_and_retention_documented(tmp_path: Path) -> None:
    out = tmp_path / "pkg"
    sr.write_package(out)
    perms = (out / "github-permissions.md").read_text().lower()
    assert "least-privilege" in perms
    retention = (out / "retention-deletion-policy.md").read_text().lower()
    assert "delete" in retention
