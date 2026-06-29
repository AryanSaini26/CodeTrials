"""Tests for the demo repository generator (Phase 31). Fake secrets only."""

from __future__ import annotations

from pathlib import Path

import pytest

from codetrials.remediation.demo_repo import TEMPLATES, create_demo_repo
from codetrials.remediation.importers import import_findings


def test_all_templates_generate(tmp_path: Path) -> None:
    for template in TEMPLATES:
        out = tmp_path / template
        create_demo_repo(template, out)
        assert out.is_dir()
        assert (out / "README.md").is_file()


def test_sqli_repo_has_scanner_and_source(tmp_path: Path) -> None:
    out = tmp_path / "sqli"
    create_demo_repo("python-api-sqli", out)
    assert (out / "app/db.py").is_file()
    assert (out / "scanner/codeql.sarif").is_file()
    findings = import_findings("sarif", out / "scanner/codeql.sarif")
    assert findings and findings[0].category == "sqli"


def test_dependency_repo_importable(tmp_path: Path) -> None:
    out = tmp_path / "dep"
    create_demo_repo("npm-dependency-cve", out)
    findings = import_findings("npm-audit", out / "scanner/npm-audit.json")
    assert findings and findings[0].package == "lodash"


def test_deterministic(tmp_path: Path) -> None:
    a = tmp_path / "a"
    b = tmp_path / "b"
    create_demo_repo("python-api-sqli", a)
    create_demo_repo("python-api-sqli", b)
    assert (a / "app/db.py").read_text() == (b / "app/db.py").read_text()


def test_secret_repo_uses_fake_secret(tmp_path: Path) -> None:
    out = tmp_path / "secret"
    create_demo_repo("secret-leak", out)
    content = (out / ".env").read_text(encoding="utf-8")
    assert "AKIAIOSFODNN7EXAMPLE" in content  # documented fake fixture


def test_unknown_template(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        create_demo_repo("not-a-template", tmp_path / "x")
