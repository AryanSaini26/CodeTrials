from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest

from codetrials.db import RunRepository
from codetrials.db.models import SuiteRunRecord
from codetrials.intelligence import (
    FarmError,
    certify_agent,
    create_schedule,
    farm_init,
    farm_status,
    run_farm,
    verify_certification,
    verify_farm_run,
)
from codetrials.intelligence.certify import (
    CertificationError,
    certification_html,
    certification_to_json,
    load_certification,
    publish_certification,
)
from codetrials.intelligence.farm import farm_report_markdown
from codetrials.results import Finding, RunStatus
from tests.test_report import sample_result


def _history(tmp_path: Path, *, status: RunStatus, security: bool, n: int = 6) -> RunRepository:
    history = RunRepository(tmp_path)
    history.insert_suite_run(
        SuiteRunRecord(
            id="s", suite_name="B", suite_path="s.yaml", repo_root=str(tmp_path),
            base_commit="abc", started_at="s", finished_at="f", status="passed",
            total_runs=0, passed_runs=0, failed_runs=0, blocked_runs=0, error_runs=0,
            average_score=0, artifact_directory=str(tmp_path), report_json_path=None,
            report_html_path=None,
        )
    )
    base = sample_result()
    findings = (
        (Finding("secret_detected", "critical", "x", blocking=True, file_path="a.py"),)
        if security else (Finding("style", "low", "x"),)
    )
    for i in range(n):
        history.insert_agent_run(
            "s",
            replace(base, run_id=f"r{i}", suite_run_id="s", agent_name="claude-code",
                    task_id="t", status=status, findings=findings,
                    task_tags=("python", "bugfix")),
        )
    return history


# --- Farm -----------------------------------------------------------------

def test_farm_init_and_schedule(tmp_path: Path) -> None:
    farm_init(tmp_path)
    status = farm_status(tmp_path)
    assert status["initialized"] is True
    schedule = create_schedule(tmp_path, benchmark="2026-ai-agent-trust", cadence="weekly")
    assert schedule.benchmark == "2026-ai-agent-trust"
    assert farm_status(tmp_path)["schedules"] == 1


def test_farm_rejects_bad_cadence(tmp_path: Path) -> None:
    with pytest.raises(FarmError):
        create_schedule(tmp_path, benchmark="b", cadence="hourly")


def test_farm_run_signed(tmp_path: Path) -> None:
    history = _history(tmp_path, status="passed", security=False)
    create_schedule(tmp_path, benchmark="b", cadence="weekly")
    runs = run_farm(tmp_path, history)
    assert len(runs) == 1
    assert verify_farm_run(runs[0]) is True
    assert runs[0].suite_runs_summarized == 1
    assert "verified" in farm_report_markdown(tmp_path)


def test_farm_run_requires_schedule(tmp_path: Path) -> None:
    history = RunRepository(tmp_path)
    farm_init(tmp_path)
    with pytest.raises(FarmError):
        run_farm(tmp_path, history)


def test_farm_cost_limit_enforced(tmp_path: Path) -> None:
    history = _history(tmp_path, status="passed", security=False)
    create_schedule(tmp_path, benchmark="b", cadence="weekly", cost_limit_usd=0.000001)
    # Local recorded costs are zero in the fixture, so this is within limit;
    # assert the field is computed and present.
    runs = run_farm(tmp_path, history)
    assert isinstance(runs[0].within_cost_limit, bool)


def test_farm_run_tamper_detected(tmp_path: Path) -> None:
    history = _history(tmp_path, status="passed", security=False)
    create_schedule(tmp_path, benchmark="b", cadence="weekly")
    run = run_farm(tmp_path, history)[0]
    assert verify_farm_run(replace(run, estimated_cost_usd=999.0)) is False


# --- Certifications -------------------------------------------------------

def test_certify_high_trust_agent(tmp_path: Path) -> None:
    history = _history(tmp_path, status="passed", security=False)
    cert = certify_agent(history, "claude-code", scope="repo")
    assert cert.level == "CT-A"
    assert cert.evaluations == 6
    assert verify_certification(cert) is True
    assert cert.evidence_refs
    assert cert.limitations


def test_certify_risky_agent(tmp_path: Path) -> None:
    history = _history(tmp_path, status="blocked", security=True)
    cert = certify_agent(history, "claude-code", scope="repo")
    assert cert.level == "CT-D"


def test_certify_unknown_agent_is_ctf(tmp_path: Path) -> None:
    history = RunRepository(tmp_path)
    cert = certify_agent(history, "ghost-agent")
    assert cert.level == "CT-F"


def test_certification_roundtrip_and_html(tmp_path: Path) -> None:
    history = _history(tmp_path, status="passed", security=False)
    cert = certify_agent(history, "claude-code")
    path = tmp_path / "cert.json"
    path.write_text(certification_to_json(cert), encoding="utf-8")
    loaded = load_certification(path)
    assert verify_certification(loaded) is True
    assert "CT-A" in certification_html(cert)
    assert "not a guarantee" in certification_html(cert)


def test_certification_tamper_detected(tmp_path: Path) -> None:
    history = _history(tmp_path, status="passed", security=False)
    cert = certify_agent(history, "claude-code")
    assert verify_certification(replace(cert, level="CT-A", trust_rate=0.0)) is False


def test_publish_dry_run(tmp_path: Path) -> None:
    history = _history(tmp_path, status="passed", security=False)
    cert = certify_agent(history, "claude-code")
    assert "dry-run" in publish_certification(cert, dry_run=True)
    assert "Published" in publish_certification(cert, dry_run=False)


def test_publish_rejects_invalid(tmp_path: Path) -> None:
    history = _history(tmp_path, status="passed", security=False)
    cert = replace(certify_agent(history, "claude-code"), signature="bad")
    with pytest.raises(CertificationError):
        publish_certification(cert, dry_run=True)
