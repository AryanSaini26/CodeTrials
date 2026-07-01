from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.incident.demo_fixture import (
    DEMO_FIXTURE_SCENARIOS,
    build_demo_fixture,
    write_demo_fixture,
)
from tests.git_helpers import create_repository


def test_demo_fixture_builds_all_scenarios_public_safe() -> None:
    for scenario in DEMO_FIXTURE_SCENARIOS:
        fixture = build_demo_fixture(scenario)
        payload = json.dumps(fixture.to_dict(), sort_keys=True)
        assert fixture.incident.incident_id.startswith("ctinc_demo_")
        assert fixture.telemetry_summary["source"] == "codetrials_demo_fixture"
        assert fixture.expected_attribution["classification"]
        for forbidden in ("fixture://", "raw logs", "stack trace", "customer email", "AKIA"):
            assert forbidden not in payload


def test_demo_fixture_write_is_deterministic(tmp_path: Path) -> None:
    first = write_demo_fixture("ai-payment-regression", tmp_path / "one")
    second = write_demo_fixture("ai-payment-regression", tmp_path / "two")

    for name in ("incident.json", "release.json", "telemetry-summary.json",
                 "expected-attribution.json", "README.md"):
        assert (first / name).read_text(encoding="utf-8") == (
            second / name).read_text(encoding="utf-8")


def test_demo_fixture_cli_list_and_create(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo = create_repository(tmp_path / "repo")
    monkeypatch.chdir(repo)
    runner = CliRunner()

    listed = runner.invoke(app, ["incident", "demo-fixture", "list"])
    assert listed.exit_code == 0
    assert "ai-payment-regression" in listed.output

    out = tmp_path / "fixtures"
    created = runner.invoke(
        app,
        [
            "incident",
            "demo-fixture",
            "create",
            "--scenario",
            "ai-auth-regression",
            "--out",
            str(out),
        ],
    )
    assert created.exit_code == 0
    target = out / "ai-auth-regression"
    assert (target / "incident.json").is_file()
    assert (target / "release.json").is_file()
    expected = json.loads((target / "expected-attribution.json").read_text(encoding="utf-8"))
    assert expected["classification"] in {"possible", "likely", "confirmed_by_fixture"}


def test_demo_fixture_cli_rejects_unknown(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.chdir(create_repository(tmp_path / "repo"))
    result = CliRunner().invoke(
        app,
        ["incident", "demo-fixture", "create", "--scenario", "nope"],
    )
    assert result.exit_code == 1
    assert "unknown incident demo fixture scenario" in result.output
