"""Tests for v1.3 Agent Execution Kernel readiness (Phase 32)."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.release.v1_3 import (
    v1_3_readiness,
    v1_3_readiness_markdown,
    v1_3_readiness_summary,
    write_readiness_reports,
)

_ROOT = Path(__file__).resolve().parents[1]


def test_readiness_passes_on_repo() -> None:
    checks = v1_3_readiness(_ROOT)
    failures = [c for c in checks if c.status == "fail"]
    assert not failures, [(c.name, c.detail) for c in failures]


def test_functional_checks_present() -> None:
    names = {c.name for c in v1_3_readiness(_ROOT)}
    assert "kernel: attack suite" in names
    assert "kernel: demo lab" in names
    assert "kernel: proof verifies" in names
    assert "kernel: local-sim available" in names


def test_optional_backends_are_warn_not_fail() -> None:
    checks = v1_3_readiness(_ROOT)
    optional = [c for c in checks if "(optional)" in c.name]
    assert optional
    assert all(c.status in ("ok", "warn") for c in optional)


def test_reports_written(tmp_path: Path) -> None:
    checks = v1_3_readiness(_ROOT)
    directory = write_readiness_reports(tmp_path, checks)
    for name in (
        "v1.3-agent-execution-kernel-readiness.json",
        "v1.3-agent-execution-kernel-readiness.md",
        "v1.3-agent-execution-kernel-readiness.html",
    ):
        assert (directory / name).is_file()
    data = json.loads((directory / "v1.3-agent-execution-kernel-readiness.json").read_text())
    assert data["summary"]["fail"] == 0


def test_markdown_and_summary() -> None:
    checks = v1_3_readiness(_ROOT)
    summary = v1_3_readiness_summary(checks)
    assert summary["ok"] > 0
    md = v1_3_readiness_markdown(checks)
    assert "v1.3 readiness" in md
