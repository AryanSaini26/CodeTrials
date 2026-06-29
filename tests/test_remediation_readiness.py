"""Tests for v1.4 Verified Remediation Factory readiness (Phase 34)."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.release.v1_4 import (
    v1_4_readiness,
    v1_4_readiness_markdown,
    v1_4_readiness_summary,
    write_readiness_reports,
)

_ROOT = Path(__file__).resolve().parents[1]


def test_readiness_passes_on_repo() -> None:
    checks = v1_4_readiness(_ROOT)
    failures = [(c.name, c.detail) for c in checks if c.status == "fail"]
    assert not failures, failures


def test_functional_checks_present() -> None:
    names = {c.name for c in v1_4_readiness(_ROOT)}
    assert "remediation: workflow" in names
    assert "remediation: attack suite" in names
    assert "remediation: proof verifies" in names


def test_reports_written(tmp_path: Path) -> None:
    checks = v1_4_readiness(_ROOT)
    directory = write_readiness_reports(tmp_path, checks)
    for name in (
        "v1.4-verified-remediation-readiness.json",
        "v1.4-verified-remediation-readiness.md",
        "v1.4-verified-remediation-readiness.html",
    ):
        assert (directory / name).is_file()
    data = json.loads((directory / "v1.4-verified-remediation-readiness.json").read_text())
    assert data["summary"]["fail"] == 0


def test_markdown_and_summary() -> None:
    checks = v1_4_readiness(_ROOT)
    assert v1_4_readiness_summary(checks)["ok"] > 0
    assert "v1.4 readiness" in v1_4_readiness_markdown(checks)
