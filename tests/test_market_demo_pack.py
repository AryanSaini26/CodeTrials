"""Public Launch Surface demo-pack tests."""

from __future__ import annotations

from pathlib import Path

from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.market.demo_pack import generate_market_demo_pack, market_demo_pack_files
from codetrials.market.public_assets import load_public_asset_validation

runner = CliRunner()


def test_market_demo_pack_generates_expected_files(tmp_path: Path) -> None:
    out = generate_market_demo_pack(tmp_path / "market-demo")

    for relative in market_demo_pack_files():
        assert (out / relative).exists(), relative
    validation = load_public_asset_validation(out / "public-asset-validation.json")
    assert validation.state == "public_assets_valid"
    assert not validation.issues
    assert "local_demo / sample" in (out / "README.md").read_text(encoding="utf-8")
    assert "screenshot checklist" in (
        out / "screenshot-checklist.md"
    ).read_text(encoding="utf-8").lower()


def test_market_demo_pack_is_public_safe(tmp_path: Path) -> None:
    out = generate_market_demo_pack(tmp_path / "market-demo")
    text = "\n".join(
        path.read_text(encoding="utf-8", errors="ignore")
        for path in out.rglob("*")
        if path.is_file() and path.suffix.lower() in {".html", ".json", ".md", ".txt"}
    ).lower()

    for forbidden in (
        "buyer@example.invalid",
        "trusted by acmecorp",
        "guaranteed roi",
        "soc 2 certified",
        "customer logos.",
        "https://github.com/",
    ):
        assert forbidden not in text


def test_market_demo_pack_cli_generates_pack(tmp_path: Path) -> None:
    out = tmp_path / "market-demo"

    result = runner.invoke(app, ["market", "demo-pack", "--out", str(out)])

    assert result.exit_code == 0, result.output
    assert "Wrote Public Launch Surface demo pack" in result.output
    assert (out / "README.md").is_file()
    assert (out / "market-report.html").is_file()


def test_market_demo_pack_cli_rejects_unknown_scenario(tmp_path: Path) -> None:
    result = runner.invoke(
        app,
        [
            "market",
            "demo-pack",
            "--scenario",
            "unknown",
            "--out",
            str(tmp_path / "market-demo"),
        ],
    )

    assert result.exit_code == 2
    assert "unknown market demo-pack scenario" in result.output
