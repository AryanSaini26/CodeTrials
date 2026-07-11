# pyright: reportMissingParameterType=false, reportUnknownMemberType=false
"""v3.1 Public Launch Surface sample report gallery tests."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.market.report_gallery import (
    REPORT_GALLERY_SAMPLES,
    build_report_gallery,
    generate_report_gallery,
    render_report_gallery_index,
    validate_report_gallery,
)
from tests.git_helpers import create_repository

runner = CliRunner()


def _write_full_source(root: Path) -> Path:
    source = root / ".codetrials"
    files = {
        "console-report.html": "<html>sample console report</html>",
        "sensor-report.html": "<html>sample sensor report</html>",
        "adr-report.html": "<html>sample adr report</html>",
        "trust-report.html": "<html>sample trust report</html>",
        "launch-security-review-package/README.md": "# Sample security review package",
        "proof-verification.json": '{"status":"valid","label":"sample"}',
        "assessment-summary.md": "# Sample assessment summary",
    }
    for relative, text in files.items():
        path = source / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return source


def test_market_report_gallery_full_generation_has_index_and_safe_samples(tmp_path: Path) -> None:
    source = _write_full_source(tmp_path)
    gallery = generate_report_gallery(source, tmp_path / "site" / "reports")

    assert gallery.warnings == ()
    assert {sample.key for sample in gallery.samples} == set(REPORT_GALLERY_SAMPLES)
    assert all(sample.status == "available" for sample in gallery.samples)
    assert all(sample.artifact_hash for sample in gallery.samples)

    out = tmp_path / "site" / "reports"
    assert (out / "index.html").is_file()
    assert (out / "gallery.json").is_file()
    for sample in REPORT_GALLERY_SAMPLES:
        assert (out / f"{sample}.html").is_file()
    assert validate_report_gallery(out).ok
    assert "local_demo" in (out / "index.html").read_text(encoding="utf-8")


def test_market_report_gallery_partial_and_missing_reports_are_warnings(tmp_path: Path) -> None:
    source = tmp_path / ".codetrials"
    source.mkdir()
    (source / "console-report.html").write_text("<html>sample console</html>", encoding="utf-8")

    gallery = build_report_gallery(source)
    assert len(gallery.warnings) == len(REPORT_GALLERY_SAMPLES) - 1
    assert any(sample.status == "missing" for sample in gallery.samples)

    out = tmp_path / "reports"
    generate_report_gallery(source, out)
    result = validate_report_gallery(out)
    assert result.ok
    assert len(result.warnings) == len(REPORT_GALLERY_SAMPLES) - 1

    missing_gallery = generate_report_gallery(tmp_path / "missing-source", tmp_path / "missing-out")
    assert len(missing_gallery.warnings) == len(REPORT_GALLERY_SAMPLES)
    assert validate_report_gallery(tmp_path / "missing-out").ok


def test_market_report_gallery_privacy_validation_rejects_unsafe_pages(tmp_path: Path) -> None:
    out = tmp_path / "reports"
    generate_report_gallery(_write_full_source(tmp_path), out)

    index = render_report_gallery_index(build_report_gallery(tmp_path / ".codetrials"))
    assert "source-free public gallery" in index.lower()
    assert "customers include" not in index.lower()

    unsafe = out / "console_report.html"
    unsafe.write_text(
        "<html><body>local_demo sample source-free AKIA1234567890ABCDEF "
        "buyer@example.invalid trusted by customers</body></html>",
        encoding="utf-8",
    )
    result = validate_report_gallery(out)
    assert not result.ok
    assert any("secret-like" in error for error in result.errors)
    assert any("email-like" in error for error in result.errors)
    assert any("trusted by" in error for error in result.errors)


def test_market_report_gallery_cli_generate_validate(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    source = _write_full_source(root)
    monkeypatch.chdir(root)

    help_result = runner.invoke(app, ["market", "report-gallery", "--help"])
    assert help_result.exit_code == 0, help_result.output
    for command in ("generate", "validate"):
        assert command in help_result.output

    generate_result = runner.invoke(
        app,
        [
            "market",
            "report-gallery",
            "generate",
            "--from",
            str(source),
            "--out",
            "site/reports",
        ],
    )
    assert generate_result.exit_code == 0, generate_result.output
    manifest = json.loads((root / "site" / "reports" / "gallery.json").read_text())
    assert len(manifest["samples"]) == len(REPORT_GALLERY_SAMPLES)

    validate_result = runner.invoke(app, ["market", "report-gallery", "validate", "site/reports"])
    assert validate_result.exit_code == 0, validate_result.output
    assert "Report gallery valid" in validate_result.output

    bad_result = runner.invoke(app, ["market", "report-gallery", "validate", "missing"])
    assert bad_result.exit_code == 1
    assert "not found" in bad_result.output
