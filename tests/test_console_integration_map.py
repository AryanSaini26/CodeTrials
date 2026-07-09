# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 1: v2.9 integration map + Unified Console skeleton."""

from __future__ import annotations

from pathlib import Path

from codetrials.console import reasons, store
from codetrials.console.common import find_forbidden_keys, sign_canonical, verify_signature

_REPO = Path(__file__).resolve().parents[1]


def test_integration_map_exists_and_names_reuse() -> None:
    doc = _REPO / "docs/engineering/v2.9-unified-console-integration-map.md"
    assert doc.is_file()
    text = " ".join(doc.read_text(encoding="utf-8").lower().split())
    for needle in (
        "reuse and summarize" if "reuse and summarize" in text else "reuses and summarizes",
        "do not rebuild",
        "gateway.common",
        "find_forbidden_keys",
        "setup", "sessions", "incidents", "trust", "evidence",
        "10-minute demo",
    ):
        assert needle in text, needle


def test_reason_codes_registry() -> None:
    assert len(reasons.CONSOLE_REASON_CODES) == 10
    assert reasons.is_reason("CONSOLE_PROOFS_INVALID")
    proofs_invalid = reasons.reason("CONSOLE_PROOFS_INVALID")
    assert proofs_invalid is not None and proofs_invalid.severity == "critical"
    assert reasons.decision_for_reason("CONSOLE_STATE_VALID") == "console_state_valid"


def test_canonical_vocabularies() -> None:
    assert reasons.CONSOLE_AREAS == ("setup", "sessions", "incidents", "trust", "evidence")
    assert "github-mcp-ci-agent-trace" in reasons.DEMO_SCENARIOS
    assert reasons.worst_risk_bucket(("low", "critical", "medium")) == "critical"
    assert reasons.worst_risk_bucket(("unknown",)) == "unknown"


def test_store_layout_roundtrip(tmp_path: Path) -> None:
    store.init_layout(tmp_path)
    assert store.is_initialized(tmp_path)
    store.save_latest(tmp_path, "console-state.json", {"schema_version": "1.0"})
    assert store.load_latest(tmp_path, "console-state.json") == {"schema_version": "1.0"}
    store.save_record(tmp_path, "states", "s1", {"a": 1})
    assert store.load_record(tmp_path, "states", "latest") == {"a": 1}
    assert store.status_summary(tmp_path)["initialized"] is True
    assert store.doctor(tmp_path)["state"] in {"console_ready", "console_state_invalid"}


def test_store_clean_is_confirm_gated(tmp_path: Path) -> None:
    store.init_layout(tmp_path)
    assert store.clean(tmp_path, confirm=False)
    assert store.is_initialized(tmp_path)
    store.clean(tmp_path, confirm=True)
    assert not store.is_initialized(tmp_path)


def test_signing_boundary_shared() -> None:
    payload = {"area": "sessions", "risk_bucket": "low"}
    sig = sign_canonical(payload)
    assert verify_signature(payload, sig)
    assert not verify_signature({"area": "trust"}, sig)
    assert find_forbidden_keys(payload) == []
