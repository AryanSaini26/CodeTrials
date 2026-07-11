# pyright: reportMissingParameterType=false, reportUnknownMemberType=false
"""v3.1 Public Launch Surface public asset validation tests."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.market.public_assets import (
    explain_public_asset_validation,
    load_public_asset_validation,
    validate_public_assets,
    write_public_asset_validation,
)
from tests.git_helpers import create_repository

runner = CliRunner()


def _write_valid_site(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    (path / "index.html").write_text(
        "<html><body><h1>CodeTrials local_demo sample</h1>"
        "<p>Source-free assessment summary with no private buyer data.</p></body></html>",
        encoding="utf-8",
    )
    (path / "reports.md").write_text(
        "# Sample reports\n\nLabel: local_demo / sample. Proof status: valid sample hash.",
        encoding="utf-8",
    )
    return path


def test_market_public_assets_validate_valid_site_and_explain(tmp_path: Path) -> None:
    site = _write_valid_site(tmp_path / "site")

    report = validate_public_assets(site)
    assert report.state == "public_assets_valid"
    assert len(report.checked_files) == 2
    assert report.issues == []

    report_path = tmp_path / "public-asset-validation.json"
    written = write_public_asset_validation(site, report_path)
    assert written.state == "public_assets_valid"
    loaded = load_public_asset_validation(report_path)
    assert loaded.summary.startswith("Public assets valid")
    explanation = explain_public_asset_validation(report_path)
    assert "No forbidden private data" in explanation


def test_market_public_assets_reject_forbidden_private_data_and_fake_claims(
    tmp_path: Path,
) -> None:
    site = _write_valid_site(tmp_path / "site")
    (site / "bad.md").write_text(
        "# CodeTrials\n\n"
        "Label: local_demo / sample. Trusted by customer logos with $100000 revenue. "
        "SOC 2 certified and production deployment succeeded. Contact buyer@example.invalid "
        "at https://example.invalid with AKIA1234567890ABCDEF.",
        encoding="utf-8",
    )

    report = validate_public_assets(site)
    categories = {issue.category for issue in report.issues}
    assert report.state == "public_assets_invalid"
    assert "fake_customer" in categories
    assert "fake_revenue" in categories
    assert "fake_compliance" in categories
    assert "fake_production" in categories
    assert "email" in categories
    assert "url" in categories
    assert "secret_like_value" in categories
    assert all("buyer@example" not in issue.context for issue in report.issues)


def test_market_public_assets_reject_missing_labels_missing_paths_and_ips(
    tmp_path: Path,
) -> None:
    site = tmp_path / "site"
    site.mkdir()
    (site / "plain.md").write_text("CodeTrials public page with 192.168.0.1", encoding="utf-8")

    report = validate_public_assets(site)
    categories = {issue.category for issue in report.issues}
    assert "unlabeled_demo_data" in categories
    assert "ip_address" in categories

    missing = validate_public_assets(tmp_path / "missing")
    assert missing.state == "public_assets_invalid"
    assert missing.issues[0].category == "missing_path"


def test_market_public_assets_cli_validate_and_explain(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    _write_valid_site(root / "site")

    result = runner.invoke(
        app,
        [
            "market",
            "validate-public-assets",
            "--path",
            "site",
            "--out",
            "public-asset-validation.json",
        ],
    )
    assert result.exit_code == 0, result.output
    payload = json.loads((root / "public-asset-validation.json").read_text(encoding="utf-8"))
    assert payload["state"] == "public_assets_valid"

    explain = runner.invoke(
        app,
        [
            "market",
            "validate-public-assets",
            "explain",
            "public-asset-validation.json",
            "--out",
            "public-asset-validation.md",
        ],
    )
    assert explain.exit_code == 0, explain.output
    assert (root / "public-asset-validation.md").is_file()

    (root / "site" / "bad.md").write_text(
        "local_demo sample customers include private@example.invalid",
        encoding="utf-8",
    )
    bad = runner.invoke(
        app,
        [
            "market",
            "validate-public-assets",
            "--path",
            "site",
            "--out",
            "bad-validation.json",
        ],
    )
    assert bad.exit_code == 1
    assert "Public assets invalid" in bad.output
