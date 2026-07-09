# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 18: v2.8 readiness + docs existence."""

from __future__ import annotations

from pathlib import Path

from codetrials.release.v2_8 import (
    v2_8_readiness,
    v2_8_readiness_markdown,
    v2_8_readiness_summary,
    write_readiness_reports,
)

_REPO = Path(__file__).resolve().parents[1]


def test_readiness_runs_and_passes_required() -> None:
    checks = v2_8_readiness(_REPO)
    summary = v2_8_readiness_summary(checks)
    assert summary["fail"] == 0, [c.name for c in checks if c.status == "fail"]
    assert summary["ok"] > 50


def test_readiness_reports_written(tmp_path: Path) -> None:
    checks = v2_8_readiness(_REPO)
    directory = write_readiness_reports(tmp_path, checks)
    for ext in ("json", "md", "html"):
        assert (directory / f"v2.8-agent-telemetry-sensor-runtime-readiness.{ext}").is_file()


def test_readiness_markdown_no_secrets() -> None:
    md = v2_8_readiness_markdown(v2_8_readiness(_REPO))
    assert "Agent Telemetry Sensor Runtime" in md
    assert "password" not in md.lower()


def test_optional_checks_labeled() -> None:
    checks = v2_8_readiness(_REPO)
    optional = [c for c in checks if "(optional)" in c.name]
    assert optional
    assert all(c.status == "warn" for c in optional)


def test_docs_exist() -> None:
    for doc in (
        "docs/architecture/agent-telemetry-sensor-runtime.md",
        "docs/architecture/sensor-telemetry-schema.md",
        "docs/architecture/sensor-event-store.md",
        "docs/architecture/sensor-replay-lab.md",
        "docs/security/sensor-threat-model.md",
        "docs/security/sensor-privacy-boundaries.md",
        "docs/security/sensor-proof-format.md",
        "docs/integrations/sensor-github-webhooks.md",
        "docs/integrations/sensor-mcp.md",
        "docs/integrations/sensor-ci.md",
        "docs/integrations/sensor-local-agent-wrapper.md",
        "docs/integrations/sensor-otel-export.md",
        "docs/demo/sensor-demo-script.md",
        "docs/engineering/v2.8-agent-telemetry-sensor-runtime-readiness.md",
    ):
        assert (_REPO / doc).is_file(), doc


def test_docs_do_not_overclaim() -> None:
    privacy = (_REPO / "docs/security/sensor-privacy-boundaries.md").read_text(encoding="utf-8")
    assert "source-free" in privacy.lower()
    threat = (_REPO / "docs/security/sensor-threat-model.md").read_text(encoding="utf-8").lower()
    assert "does not" in threat  # honest non-goals
