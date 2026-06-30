"""Tests for compliance evidence mapping (Phase 23)."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.release_assurance.collect import collect_from_fixture
from codetrials.release_assurance.compliance import (
    FRAMEWORKS,
    compliance_report_html,
    map_compliance,
)

_FIX = Path(__file__).resolve().parents[1] / "fixtures" / "releases" / "ai-pr-payment-change.json"


def _evidence() -> dict[str, object]:
    return collect_from_fixture(_FIX).to_dict()


def test_ssdf_mapping() -> None:
    report = map_compliance("ssdf", _evidence())
    assert report.framework == "ssdf"
    assert report.to_dict()["total"] == 4
    ids = {c.control_id for c in report.controls}
    assert "PW.7" in ids


def test_soc2_mapping() -> None:
    report = map_compliance("soc2", _evidence())
    satisfied = {c.control_id for c in report.controls if c.satisfied}
    assert "CC8.1" in satisfied  # codeowners approval present


def test_iso_and_pci() -> None:
    for framework in ("iso27001", "pci"):
        report = map_compliance(framework, _evidence())
        assert report.framework == framework
        assert report.controls


def test_unknown_framework_defaults_ssdf() -> None:
    assert map_compliance("nope", _evidence()).framework == "ssdf"


def test_disclaimer_present() -> None:
    data = map_compliance("ssdf", _evidence()).to_dict()
    assert "not a certification" in str(data["disclaimer"])
    html = compliance_report_html(map_compliance("ssdf", _evidence()))
    assert "assistance only" not in html.lower() or "not a certification" in html


def test_public_safe() -> None:
    blob = json.dumps(map_compliance("ssdf", _evidence()).to_dict())
    for forbidden in ("https://", "/users/", "username", "raw_log"):
        assert forbidden not in blob
    assert len(FRAMEWORKS) == 4
