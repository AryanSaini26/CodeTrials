"""Tests for dependency reachability validation (Phase 16). Safe fixtures only."""

from __future__ import annotations

from pathlib import Path

from codetrials.validation.validators.dependency import (
    assess_reachability,
    reachability_report_html,
)


def _finding(package: str, dep_type_source: str = "npm_audit") -> dict[str, object]:
    return {
        "finding_id": f"ctfnd_{package}", "source": dep_type_source, "category": "dependency",
        "severity": "high", "confidence": "high", "file_category": "dependency",
        "path_hash": "x", "line_bucket": "unknown", "public_safe_summary": "dep",
        "created_at": "t", "package": package, "fixed_version": "1.0.0",
    }


def test_direct_imported_dependency_reachable(tmp_path: Path) -> None:
    (tmp_path / "package.json").write_text('{"dependencies": {"lodash": "^4"}}', encoding="utf-8")
    (tmp_path / "app.js").write_text("const _ = require('lodash');\n", encoding="utf-8")
    result = assess_reachability(tmp_path, _finding("lodash"))
    assert result.reachability == "reachable"
    assert result.decision == "require_approval"


def test_unused_dev_dependency_not_observed(tmp_path: Path) -> None:
    (tmp_path / "package.json").write_text(
        '{"devDependencies": {"mocha": "^10"}}', encoding="utf-8")
    (tmp_path / "package-lock.json").write_text("{}", encoding="utf-8")
    result = assess_reachability(tmp_path, _finding("mocha"))
    assert result.reachability in ("not_observed", "unknown")


def test_undeclared_is_unknown_not_safe(tmp_path: Path) -> None:
    (tmp_path / "package.json").write_text('{"dependencies": {}}', encoding="utf-8")
    result = assess_reachability(tmp_path, _finding("ghost-pkg"))
    assert result.reachability == "unknown"
    assert result.reachability != "safe"


def test_python_import_reachable(tmp_path: Path) -> None:
    (tmp_path / "requirements.txt").write_text("jinja2==2.11.2\n", encoding="utf-8")
    (tmp_path / "app.py").write_text("import jinja2\n", encoding="utf-8")
    result = assess_reachability(tmp_path, _finding("jinja2", "pip_audit"))
    assert result.reachability == "reachable"


def test_report_public_safe(tmp_path: Path) -> None:
    (tmp_path / "package.json").write_text('{"dependencies": {"lodash": "^4"}}', encoding="utf-8")
    (tmp_path / "app.js").write_text("const _ = require('lodash');\n", encoding="utf-8")
    html = reachability_report_html([assess_reachability(tmp_path, _finding("lodash"))])
    assert "dependency reachability" in html
    assert "lodash" in html  # public package name allowed
    assert "Conservative" in html
