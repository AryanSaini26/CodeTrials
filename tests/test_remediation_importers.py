"""Tests for scanner importers (Phase 4). Safe fixtures only."""

from __future__ import annotations

from pathlib import Path

import pytest

from codetrials.remediation.importers import (
    IMPORT_FORMATS,
    ImportError_,
    import_findings,
)

_FIX = Path(__file__).resolve().parents[1] / "fixtures" / "remediation"


def test_sarif_importer() -> None:
    findings = import_findings("sarif", _FIX / "codeql-sqli.sarif")
    assert len(findings) == 1
    f = findings[0]
    f.validate()
    assert f.source == "codeql"
    assert f.category == "sqli"
    assert f.cwe == "CWE-89"
    assert f.severity == "high"  # SARIF "error" level normalizes to high


def test_semgrep_importer() -> None:
    findings = import_findings("semgrep", _FIX / "semgrep-xss.json")
    assert findings and findings[0].category == "xss"
    assert findings[0].cwe == "CWE-79"


def test_npm_audit_importer() -> None:
    findings = import_findings("npm-audit", _FIX / "npm-audit-critical.json")
    assert findings and findings[0].source == "npm_audit"
    assert findings[0].category == "dependency"
    assert findings[0].package == "lodash"
    assert findings[0].fixed_version == "4.17.21"


def test_pip_audit_importer() -> None:
    findings = import_findings("pip-audit", _FIX / "pip-audit.json")
    assert findings and findings[0].source == "pip_audit"
    assert findings[0].package == "jinja2"
    assert findings[0].fixed_version == "2.11.3"


def test_osv_importer() -> None:
    findings = import_findings("osv", _FIX / "osv.json")
    assert findings and findings[0].source == "osv"
    assert findings[0].package == "requests"


def test_dependabot_importer() -> None:
    findings = import_findings("dependabot", _FIX / "dependabot.json")
    assert findings and findings[0].source == "dependabot"
    assert findings[0].cve == "CVE-2023-45857"


def test_secret_scan_importer() -> None:
    findings = import_findings("secret-scan", _FIX / "gitleaks-secrets.json")
    assert findings and findings[0].category == "secret"
    assert findings[0].severity == "critical"
    assert findings[0].file_category == "secret"


def test_custom_importer() -> None:
    findings = import_findings("custom", _FIX / "custom-findings.json")
    assert findings and findings[0].category == "path_traversal"
    assert findings[0].cwe == "CWE-22"


def test_all_formats_covered() -> None:
    assert set(IMPORT_FORMATS) == {
        "sarif", "semgrep", "npm-audit", "pip-audit", "osv", "dependabot",
        "secret-scan", "custom",
    }


def test_invalid_format_and_file() -> None:
    with pytest.raises(ImportError_):
        import_findings("nope", _FIX / "osv.json")
    with pytest.raises(ImportError_):
        import_findings("sarif", _FIX / "missing.sarif")


def test_public_summary_has_no_raw_path(tmp_path: Path) -> None:
    findings = import_findings("custom", _FIX / "custom-findings.json")
    public = findings[0].to_public_dict()
    assert "app/files.py" not in str(public)
    assert public["path_hash"]
