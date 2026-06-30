"""Tests for the release simulation engine (Phase 10)."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.release_assurance.policy import compile_policy
from codetrials.release_assurance.simulate import (
    simulate_releases,
    simulation_report_html,
    simulation_summary,
)

_HISTORY = json.loads(
    (Path(__file__).resolve().parents[1] / "fixtures" / "releases" / "release-history.json")
    .read_text(encoding="utf-8")
)["releases"]


def _result(tmp_path: Path):
    return simulate_releases(compile_policy(tmp_path), _HISTORY, window="90d")


def test_counts_add_up(tmp_path: Path) -> None:
    result = _result(tmp_path)
    assert result.releases_evaluated == len(_HISTORY)
    total = (result.would_pass + result.would_require_monitoring
             + result.would_require_approval + result.would_block)
    assert total == len(_HISTORY)


def test_blocked_incomplete_evidence(tmp_path: Path) -> None:
    # Two history entries have evidence_complete=false.
    assert _result(tmp_path).would_block == 2


def test_prevented_regressions_conservative(tmp_path: Path) -> None:
    result = _result(tmp_path)
    # Only blocked-and-unsafe/degraded count as prevented; both incomplete entries were unsafe.
    assert result.prevented_regressions_estimate <= result.would_block
    assert result.prevented_regressions_estimate == 2


def test_false_positive_conservative(tmp_path: Path) -> None:
    result = _result(tmp_path)
    assert result.false_positive_estimate <= max(1, result.would_require_approval)


def test_summary_and_report(tmp_path: Path) -> None:
    result = _result(tmp_path)
    summary = simulation_summary(result)
    assert "would have passed" in summary
    html = simulation_report_html(result)
    assert "release simulation" in html
    assert "not a production figure" in html
