"""Tests for the monitor pack generator (Phase 12)."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.release_assurance.blast_radius import build_blast_radius
from codetrials.release_assurance.collect import pr_header
from codetrials.release_assurance.monitor_pack import (
    build_monitor_pack,
    explain_monitor_pack,
    validate_monitor_pack,
    write_monitor_pack,
)
from codetrials.release_assurance.service_map import build_service_map

_FIXDIR = Path(__file__).resolve().parents[1] / "fixtures" / "releases"


def _pack(name: str):
    payload = json.loads((_FIXDIR / name).read_text(encoding="utf-8"))
    header = pr_header(payload)
    blast = build_blast_radius(header, build_service_map(header).to_dict())
    return build_monitor_pack({"release_candidate_id": "ctrel_x"}, blast.to_dict(), {})


def test_payment_monitors() -> None:
    pack = _pack("ai-pr-payment-change.json")
    assert "payment_failure_rate" in pack.monitors
    assert "payment_failure_spike" in pack.rollback_triggers


def test_auth_monitors() -> None:
    pack = _pack("ai-auth-change.json")
    assert "auth_failure_rate" in pack.monitors
    assert "database_error" in pack.monitors


def test_docs_minimal_monitors() -> None:
    pack = _pack("safe-docs-change.json")
    assert "payment_failure_rate" not in pack.monitors
    assert "auth_failure_rate" not in pack.monitors
    assert "error_rate" in pack.monitors


def test_write_and_validate(tmp_path: Path) -> None:
    pack = _pack("ai-pr-payment-change.json")
    out = write_monitor_pack(pack, tmp_path / "mp")
    assert validate_monitor_pack(out) == []
    for name in ("manifest.json", "monitors.yaml", "rollback-triggers.yaml", "README.md"):
        assert (out / name).is_file()


def test_validate_detects_missing(tmp_path: Path) -> None:
    (tmp_path / "empty").mkdir()
    problems = validate_monitor_pack(tmp_path / "empty")
    assert any("missing manifest.json" in p for p in problems)


def test_public_safe(tmp_path: Path) -> None:
    pack = _pack("ai-pr-payment-change.json")
    out = write_monitor_pack(pack, tmp_path / "mp")
    blob = "".join(
        (out / f).read_text(encoding="utf-8")
        for f in ("manifest.json", "monitors.yaml", "README.md"))
    for forbidden in ("https://", "file_path", "password", "token"):
        assert forbidden not in blob
    assert "Monitor pack" in explain_monitor_pack(out)
