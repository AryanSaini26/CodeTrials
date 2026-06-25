from __future__ import annotations

from codetrials.compliance.soc2 import (
    CONTROLS,
    readiness_summary,
    render_readiness_markdown,
)


def test_controls_cover_required_areas() -> None:
    areas = {c.area for c in CONTROLS}
    for required in (
        "access control", "audit logging", "change management", "data retention",
        "incident response", "vendor management", "availability", "confidentiality",
        "privacy", "security monitoring",
    ):
        assert required in areas


def test_summary_counts_match() -> None:
    summary = readiness_summary()
    assert sum(summary.values()) == len(CONTROLS)


def test_markdown_is_honest_and_no_cert_claim() -> None:
    md = render_readiness_markdown()
    assert "not** SOC 2 certified" in md
    assert "Honest gaps" in md
    assert all(status in md for status in ("covered", "partial", "gap"))
