"""Tests for the Firecracker microVM backend scaffold (Phase 10)."""

from __future__ import annotations

from pathlib import Path

from codetrials.kernel.backends.availability import backend_availability
from codetrials.kernel.backends.firecracker import (
    build_firecracker_plan,
    firecracker_instructions_markdown,
    kvm_available,
)
from codetrials.kernel.policy import compile_policy


def test_doctor_reports_capabilities() -> None:
    avail = backend_availability("firecracker-microvm")
    assert avail.backend_id == "firecracker-microvm"
    assert avail.status in ("experimental", "unavailable")
    if avail.status == "unavailable":
        assert avail.setup_instructions


def test_plan_generates_in_fixture_mode(tmp_path: Path) -> None:
    plan = build_firecracker_plan(compile_policy(tmp_path, "startup"))
    assert plan.plan_version == "1.0"
    assert plan.mem_size_mib > 0
    assert plan.vcpu_count >= 1
    # Without KVM the plan must be fixture mode.
    if not kvm_available():
        assert plan.fixture_mode is True
    assert "firecracker" in plan.capabilities
    assert "kvm" in plan.capabilities


def test_plan_serializes(tmp_path: Path) -> None:
    plan = build_firecracker_plan(compile_policy(tmp_path))
    data = plan.to_dict()
    assert data["plan_version"] == "1.0"
    assert isinstance(data["capabilities"], dict)


def test_instructions_doc() -> None:
    md = firecracker_instructions_markdown()
    assert md.startswith("# Firecracker microVM backend")
    assert "experimental" in md
    assert "fixture mode" in md
