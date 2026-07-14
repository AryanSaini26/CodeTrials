# pyright: reportUnknownMemberType=false
"""Phase 23: v3.5 MCP Trust release readiness."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.change.common import find_forbidden_keys
from codetrials.cli import app
from codetrials.mcp_trust.privacy import find_raw_mcp_keys
from codetrials.release.v3_5 import (
    v3_5_readiness,
    v3_5_readiness_markdown,
    v3_5_readiness_summary,
    write_readiness_reports,
)
from codetrials.risk import scan_and_redact

_REPO = Path(__file__).resolve().parents[1]
runner = CliRunner()


def _assert_public_text(text: str) -> None:
    lowered = text.lower()
    assert "raw tool description" not in lowered
    assert "raw mcp message" not in lowered
    assert "raw tool output" not in lowered
    assert "fortune 500" not in lowered
    assert "guaranteed compliance" not in lowered
    assert "customer revenue" not in lowered
    assert "private descriptor body" not in lowered
    assert not scan_and_redact(text, "v3.5-readiness-test").matches


def test_v3_5_readiness_passes_required_checks() -> None:
    checks = v3_5_readiness(_REPO)
    summary = v3_5_readiness_summary(checks)

    assert summary["fail"] == 0, [check for check in checks if check.status == "fail"]
    assert summary["ok"] > 45
    assert any(
        check.name == "mcp-trust: release check" and check.status == "ok"
        for check in checks
    )
    assert any(
        check.name == "mcp-trust: benchmark suite" and check.status == "ok"
        for check in checks
    )
    assert any(
        check.name == "mcp-trust: demo pack and privacy" and check.status == "ok"
        for check in checks
    )
    assert any(
        check.name == "mcp-trust: public artifact guard" and check.status == "ok"
        for check in checks
    )


def test_v3_5_readiness_reports_written(tmp_path: Path) -> None:
    checks = v3_5_readiness(_REPO)
    directory = write_readiness_reports(tmp_path, checks)

    for ext in ("json", "md", "html"):
        path = directory / f"v3.5-mcp-trust-readiness.{ext}"
        assert path.is_file()
        _assert_public_text(path.read_text(encoding="utf-8"))

    payload = json.loads(
        (directory / "v3.5-mcp-trust-readiness.json").read_text(encoding="utf-8")
    )
    assert payload["milestone"] == "v3.5"
    assert payload["summary"]["fail"] == 0
    assert find_forbidden_keys(payload) == []
    assert find_raw_mcp_keys(payload) == []


def test_v3_5_readiness_markdown_source_free_and_names_boundaries() -> None:
    md = v3_5_readiness_markdown(v3_5_readiness(_REPO))

    assert "MCP Trust Fabric + Tool Posture Scanner" in md
    assert "source-free" in md
    assert "no live MCP server scan" in md
    assert "Required" in md
    _assert_public_text(md)


def test_v3_5_optional_checks_are_labeled() -> None:
    optional = [check for check in v3_5_readiness(_REPO) if "(optional)" in check.name]

    assert optional
    assert {check.status for check in optional} == {"warn"}
    assert any("ruff" in check.name for check in optional)
    assert any("pytest" in check.name for check in optional)


def test_v3_5_required_failures_are_nonzero_material() -> None:
    checks = v3_5_readiness(Path("/definitely/not/codetrials"))
    summary = v3_5_readiness_summary(checks)

    assert summary["fail"] > 0
    assert any("(optional)" not in check.name and check.status == "fail" for check in checks)


def test_v3_5_readiness_cli_writes_reports(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.chdir(_REPO)
    out = tmp_path / "v3.5-readiness.md"

    result = runner.invoke(app, ["v3.5", "readiness", "--out", str(out)])

    assert result.exit_code == 0, result.output
    assert out.is_file()
    assert "CodeTrials v3.5 readiness" in result.output
    _assert_public_text(out.read_text(encoding="utf-8"))
    reports_dir = _REPO / ".codetrials" / "readiness"
    assert (reports_dir / "v3.5-mcp-trust-readiness.json").is_file()
