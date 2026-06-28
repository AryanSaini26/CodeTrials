"""Tests for kernel doctor and backend availability (Phase 3)."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.kernel.backends import (
    all_backend_availability,
    backend_availability,
)
from codetrials.kernel.doctor import (
    doctor_summary,
    doctor_to_json,
    doctor_to_markdown,
    run_doctor,
)


def test_doctor_runs_without_docker_or_gvisor() -> None:
    checks = run_doctor(None)
    names = {c.name for c in checks}
    assert {"os", "python", "docker", "gvisor-runsc", "firecracker"} <= names
    # No check should be a hard failure on a normal dev machine.
    assert all(c.status != "fail" for c in checks)


def test_doctor_optional_backends_are_friendly() -> None:
    checks = {c.name: c for c in run_doctor(None)}
    for name in ("docker", "gvisor-runsc", "firecracker", "kvm"):
        assert checks[name].optional
        assert checks[name].status in ("ok", "info")


def test_doctor_json_and_markdown() -> None:
    checks = run_doctor(None)
    data = json.loads(doctor_to_json(checks))
    assert "summary" in data and "checks" in data
    md = doctor_to_markdown(checks)
    assert md.startswith("# CodeTrials kernel doctor")
    summary = doctor_summary(checks)
    assert summary["fail"] == 0


def test_doctor_reports_config(tmp_path: Path) -> None:
    checks = {c.name: c for c in run_doctor(tmp_path)}
    assert checks["codetrials-config"].status == "info"
    (tmp_path / ".codetrials").mkdir()
    checks = {c.name: c for c in run_doctor(tmp_path)}
    assert checks["codetrials-config"].status == "ok"


def test_local_sim_always_available() -> None:
    a = backend_availability("local-sim")
    assert a.status == "available"
    assert a.tier == 0
    assert a.hard_isolation is False


def test_all_backends_reported() -> None:
    avail = {a.backend_id: a for a in all_backend_availability()}
    assert set(avail) == {
        "local-sim", "local-container", "hardened-container",
        "gvisor-runsc", "firecracker-microvm",
    }
    # Optional backends always carry a status and, when unavailable, instructions.
    for backend_id in ("gvisor-runsc", "firecracker-microvm"):
        a = avail[backend_id]
        assert a.status in ("available", "unavailable", "experimental")
        if not a.available:
            assert a.setup_instructions


def test_unknown_backend() -> None:
    a = backend_availability("vmware")
    assert a.status == "unavailable"
