# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 9: v3.2 product-experience readiness + docs existence."""

from __future__ import annotations

from pathlib import Path

from codetrials.release.v3_2 import (
    v3_2_readiness,
    v3_2_readiness_markdown,
    v3_2_readiness_summary,
    write_readiness_reports,
)

_REPO = Path(__file__).resolve().parents[1]


def test_readiness_runs_and_passes_required() -> None:
    checks = v3_2_readiness(_REPO)
    summary = v3_2_readiness_summary(checks)
    assert summary["fail"] == 0, [c.name for c in checks if c.status == "fail"]
    assert summary["ok"] > 40


def test_readiness_reports_written(tmp_path: Path) -> None:
    checks = v3_2_readiness(_REPO)
    directory = write_readiness_reports(tmp_path, checks)
    for ext in ("json", "md", "html"):
        assert (directory / f"v3.2-product-experience-readiness.{ext}").is_file()


def test_readiness_markdown_no_secrets() -> None:
    md = v3_2_readiness_markdown(v3_2_readiness(_REPO))
    assert "Product Experience" in md
    assert "password" not in md.lower()


def test_optional_checks_labeled() -> None:
    checks = v3_2_readiness(_REPO)
    optional = [c for c in checks if "(optional)" in c.name]
    assert optional
    assert all(c.status == "warn" for c in optional)


def test_frontend_scaffold_and_routes_exist() -> None:
    assert (_REPO / "frontend" / "package.json").is_file()
    for route in (
        "app/page.tsx", "app/demo/page.tsx", "app/console/page.tsx", "app/reports/page.tsx",
        "app/proof/page.tsx", "app/docs/start-here/page.tsx",
    ):
        assert (_REPO / "frontend" / route).is_file(), route


def test_design_docs_and_contributor_guide() -> None:
    for doc in (
        "frontend-brief", "design-system", "product-narrative", "ui-reference-map",
        "component-inventory", "visual-qa-checklist", "source-free-ui-rules",
    ):
        assert (_REPO / "docs" / "design" / f"{doc}.md").is_file(), doc
    assert (_REPO / "CONTRIBUTING.md").is_file()
