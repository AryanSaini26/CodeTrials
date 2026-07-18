from __future__ import annotations

import zipfile
from pathlib import Path
from typing import Any, cast

from fastapi.testclient import TestClient
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.trustops.api import create_app
from codetrials.trustops.conformance import run_adversarial_scenarios, run_conformance_scenarios
from codetrials.trustops.dashboard import render_dashboard
from codetrials.trustops.demo import run_demo
from codetrials.trustops.sdk import TrustOpsClient


def test_conformance_and_adversarial_scenarios_pass_source_free() -> None:
    conformance = run_conformance_scenarios()
    adversarial = run_adversarial_scenarios()

    assert conformance["passed"] is True
    assert adversarial["passed"] is True
    assert "reviewer@example" not in str(adversarial)


def test_demo_dashboard_api_and_sdk_are_local_source_free(tmp_path: Path) -> None:
    summary = run_demo(tmp_path, write_package=True)
    dashboard = render_dashboard(summary)
    client = cast(Any, TestClient(create_app(tmp_path)))
    sdk = TrustOpsClient(tmp_path)
    status_response = client.get("/trustops/status")
    readiness_response = client.get("/trustops/readiness")
    dashboard_response = client.get("/trustops/dashboard")
    sdk_readiness = sdk.readiness()
    sdk_summary = cast("dict[str, int]", sdk_readiness["summary"])

    assert summary["schema_version"] == "4.5"
    assert "<html" in dashboard
    assert status_response.status_code == 200
    assert readiness_response.json()["overall_mode"] == "technically_incomplete"
    assert dashboard_response.status_code == 200
    assert sdk.status()["initialized"] is True
    assert sdk_summary["fail"] >= 1
    package = tmp_path / ".codetrials" / "trustops" / "exports" / "review-package"
    assert (package / "trustops-review-package.zip").is_file()
    with zipfile.ZipFile(package / "trustops-review-package.zip") as zf:
        names = set(zf.namelist())
    assert {
        "answer-records.json",
        "answer-records.csv",
        "answer-records.md",
        "answer-records.docx",
        "answer-records.xlsx",
    } <= names
    assert "person@example" not in dashboard


def test_final_trustops_cli_surfaces(tmp_path: Path) -> None:
    runner = CliRunner()
    out = tmp_path / "trustops-package"

    for command in (
        ["trustops", "conformance", "run"],
        ["trustops", "demo", "--out", str(tmp_path / "demo.json")],
        ["trustops", "dashboard", "--out", str(tmp_path / "dashboard.html")],
        ["trustops", "export", "package", "--out", str(out)],
    ):
        result = runner.invoke(app, command)
        assert result.exit_code == 0, result.output

    assert (tmp_path / "demo.json").is_file()
    assert (tmp_path / "dashboard.html").is_file()
    assert (out / "trustops-review-package.zip").is_file()
