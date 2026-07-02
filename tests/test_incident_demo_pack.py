from __future__ import annotations

import json
import zipfile
from pathlib import Path

from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.incident.demo_pack import generate_incident_demo_pack


def test_incident_demo_pack_generates_required_layout(tmp_path: Path) -> None:
    out = generate_incident_demo_pack("ai-payment-regression-incident", tmp_path / "pack")

    expected = (
        "README.md",
        "01-incident.json",
        "02-linked-release.json",
        "03-timeline.json",
        "04-causal-graph.json",
        "05-attribution.json",
        "06-failure-classification.json",
        "07-impact.json",
        "08-recovery-plan.json",
        "09-recovery-verification.json",
        "10-postmortem.md",
        "11-followups.json",
        "12-policy-update-plan.json",
        "13-incident-proof.json",
        "14-incident-evidence-bundle.zip",
        "15-dashboard-walkthrough.md",
        "demo-script-3min.md",
        "demo-script-10min.md",
        "architecture.md",
        "proof-verification.json",
        "screenshots/README.md",
    )
    for name in expected:
        assert (out / name).is_file(), name

    verification = json.loads((out / "proof-verification.json").read_text(encoding="utf-8"))
    assert verification["proof"]["valid"] is True
    assert verification["bundle"]["verified"] is True
    with zipfile.ZipFile(out / "14-incident-evidence-bundle.zip") as archive:
        assert "incident-proof.json" in archive.namelist()


def test_incident_demo_pack_public_artifacts_have_no_forbidden_data(tmp_path: Path) -> None:
    out = generate_incident_demo_pack("ai-auth-regression-incident", tmp_path / "pack")
    combined = ""
    for path in out.rglob("*"):
        if path.is_file() and path.suffix != ".zip":
            combined += path.read_text(encoding="utf-8", errors="ignore")

    assert "local fixture" in combined or "demo data" in combined
    for forbidden in ("fixture://", "raw logs", "stack trace", "customer email", "AKIA"):
        assert forbidden not in combined


def test_incident_demo_pack_cli(tmp_path: Path) -> None:
    out = tmp_path / "incident-demo"
    result = CliRunner().invoke(
        app,
        [
            "incident",
            "demo-pack",
            "--scenario",
            "ai-payment-regression-incident",
            "--out",
            str(out),
        ],
    )

    assert result.exit_code == 0
    assert (out / "README.md").is_file()
    assert "Wrote incident demo pack" in result.output
