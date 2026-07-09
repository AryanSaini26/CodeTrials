# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 19: v2.9 readiness + docs existence."""

from __future__ import annotations

from pathlib import Path

from codetrials.release.v2_9 import (
    v2_9_readiness,
    v2_9_readiness_markdown,
    v2_9_readiness_summary,
    write_readiness_reports,
)

_REPO = Path(__file__).resolve().parents[1]


def test_readiness_runs_and_passes_required() -> None:
    checks = v2_9_readiness(_REPO)
    summary = v2_9_readiness_summary(checks)
    assert summary["fail"] == 0, [c.name for c in checks if c.status == "fail"]
    assert summary["ok"] > 40


def test_readiness_reports_written(tmp_path: Path) -> None:
    checks = v2_9_readiness(_REPO)
    directory = write_readiness_reports(tmp_path, checks)
    for ext in ("json", "md", "html"):
        assert (directory / f"v2.9-unified-console-readiness.{ext}").is_file()


def test_readiness_markdown_no_secrets() -> None:
    md = v2_9_readiness_markdown(v2_9_readiness(_REPO))
    assert "Unified Console" in md
    assert "password" not in md.lower()


def test_optional_checks_labeled() -> None:
    checks = v2_9_readiness(_REPO)
    optional = [c for c in checks if "(optional)" in c.name]
    assert optional
    assert all(c.status == "warn" for c in optional)


def test_docs_exist() -> None:
    for doc in (
        "docs/architecture/unified-console.md",
        "docs/architecture/console-state-model.md",
        "docs/architecture/console-proof-links.md",
        "docs/security/console-privacy-boundaries.md",
        "docs/demo/console-demo-script.md",
        "docs/engineering/v2.9-unified-console-readiness.md",
        "docs/engineering/v2.9-unified-console-integration-map.md",
    ):
        assert (_REPO / doc).is_file(), doc


def test_docs_do_not_overclaim() -> None:
    privacy = (_REPO / "docs/security/console-privacy-boundaries.md").read_text(encoding="utf-8")
    assert "source-free" in privacy.lower()
    arch = (_REPO / "docs/architecture/unified-console.md").read_text(encoding="utf-8").lower()
    assert "does not" in arch
