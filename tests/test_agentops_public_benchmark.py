# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportOptionalSubscript=false
"""Tests for the AgentOps public benchmark and pilot package (Phase 22)."""

from __future__ import annotations

from pathlib import Path

from codetrials.agentops.pilot import build_pilot_package, pilot_report_html
from codetrials.agentops.public_benchmark import (
    init_public_benchmark,
    public_benchmark_report_html,
    run_public_benchmark,
)


def test_public_benchmark_scaffold(tmp_path: Path) -> None:
    result = init_public_benchmark(tmp_path / "bench")
    expected = {"README.md", "methodology.md", "suite.yaml", "limitations.md", "leaderboard.json"}
    assert expected.issubset(set(result.files))
    assert (result.directory / "tasks").is_dir()
    assert (result.directory / "agents").is_dir()


def test_public_benchmark_run_leaderboard(tmp_path: Path) -> None:
    init_public_benchmark(tmp_path / "bench")
    result = run_public_benchmark(tmp_path / "bench" / "suite.yaml")
    board = list(result["leaderboard"])
    assert len(board) == 2
    agents = {row["agent"] for row in board}
    assert agents == {"fixture-good", "fixture-risky"}


def test_public_benchmark_report_html(tmp_path: Path) -> None:
    init_public_benchmark(tmp_path / "bench")
    result = run_public_benchmark(tmp_path / "bench" / "suite.yaml")
    html = public_benchmark_report_html(result)
    assert "public benchmark" in html
    assert "No production or customer data" in html


def test_methodology_and_limitations_documented(tmp_path: Path) -> None:
    result = init_public_benchmark(tmp_path / "bench")
    methodology = (result.directory / "methodology.md").read_text(encoding="utf-8")
    limitations = (result.directory / "limitations.md").read_text(encoding="utf-8")
    assert "synthetic" in methodology
    assert "not a global ranking" in limitations
    assert "No traction" in limitations


def test_pilot_package_layout(tmp_path: Path) -> None:
    result = build_pilot_package(tmp_path / "pilot")
    expected = {"README.md", "install.md", "privacy.md", "quickstart.md", "sample-report.html",
                "sample-routing-policy.yaml", "sample-pr-comment.md", "sample-email.md",
                "feedback-form.md", "demo-script-3min.md", "demo-script-10min.md"}
    assert expected.issubset(set(result.files))


def test_pilot_privacy_and_no_traction(tmp_path: Path) -> None:
    result = build_pilot_package(tmp_path / "pilot")
    privacy = (result.directory / "privacy.md").read_text(encoding="utf-8")
    assert "local-first" in privacy
    assert "never contain source code" in privacy
    combined = "\n".join(
        (result.directory / name).read_text(encoding="utf-8") for name in result.files)
    for forbidden in ("customers trust us", "ARR", "$", "10,000 users"):
        assert forbidden not in combined


def test_pilot_report_html(tmp_path: Path) -> None:
    build_pilot_package(tmp_path / "pilot")
    html = pilot_report_html(tmp_path / "pilot")
    assert "pilot report" in html
    assert "No traction or customer claims" in html
