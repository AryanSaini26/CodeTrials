from __future__ import annotations

import os
from pathlib import Path

from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.demo_pack import generate_demo_pack
from codetrials.release.v1_2 import (
    v1_2_readiness,
    v1_2_readiness_markdown,
    v1_2_readiness_summary,
)
from codetrials.site import STANDARD_SITE_PAGES, generate_standard_site

runner = CliRunner()
_REPO_ROOT = Path(__file__).resolve().parents[1]


def test_generate_demo_pack_contains_scripts_reports_and_placeholders(tmp_path: Path) -> None:
    result = generate_demo_pack(tmp_path / "demo-pack")
    names = {path.relative_to(result.out_dir).as_posix() for path in result.files}
    assert "scripts/run-north-star.sh" in names
    assert "reports/standard-report.html" in names
    assert "screenshots/README.md" in names
    assert "narrative/funding-narrative.md" in names
    script = result.out_dir / "scripts" / "run-north-star.sh"
    assert os.access(script, os.X_OK)
    assert "AI Agent PR Firewall" in (
        result.out_dir / "narrative" / "funding-narrative.md"
    ).read_text(encoding="utf-8")


def test_generate_standard_site_contains_required_pages(tmp_path: Path) -> None:
    result = generate_standard_site(tmp_path / "standard-site")
    assert set(result.pages) == set(STANDARD_SITE_PAGES)
    for page in STANDARD_SITE_PAGES:
        assert (result.out_dir / f"{page}.html").exists()
    index = (result.out_dir / "index.html").read_text(encoding="utf-8")
    verifier = (result.out_dir / "verifier.html").read_text(encoding="utf-8")
    assert "Agent Change Verification Standard" in index
    assert "codetrials-verify" in verifier


def test_v1_2_readiness_is_green_on_repo() -> None:
    checks = v1_2_readiness(_REPO_ROOT)
    summary = v1_2_readiness_summary(checks)
    assert summary["fail"] == 0
    markdown = v1_2_readiness_markdown(checks)
    assert "v1.2 readiness" in markdown
    assert "ACV" in markdown


def test_demo_pack_site_and_readiness_cli(tmp_path: Path) -> None:
    demo = runner.invoke(app, ["demo-pack", "generate", "--out", str(tmp_path / "pack")])
    site = runner.invoke(app, ["site", "standard", "--out", str(tmp_path / "site")])
    readiness = runner.invoke(app, ["v1.2", "readiness", "--out", str(tmp_path / "ready.md")])
    assert demo.exit_code == 0, demo.output
    assert site.exit_code == 0, site.output
    assert readiness.exit_code == 0, readiness.output
    assert (tmp_path / "pack" / "reports" / "standard-report.html").exists()
    assert (tmp_path / "site" / "schema.html").exists()
    assert "CodeTrials v1.2 readiness" in (tmp_path / "ready.md").read_text(encoding="utf-8")
