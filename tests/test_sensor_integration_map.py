# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 1: v2.8 integration map + Sensor Runtime skeleton (reasons, store, common)."""

from __future__ import annotations

from pathlib import Path

from codetrials.sensor import reasons, store
from codetrials.sensor.common import find_forbidden_keys, sign_canonical, verify_signature

_REPO = Path(__file__).resolve().parents[1]


def test_integration_map_exists_and_names_reuse() -> None:
    doc = _REPO / "docs/engineering/v2.8-agent-telemetry-sensor-runtime-integration-map.md"
    assert doc.is_file()
    text = " ".join(doc.read_text(encoding="utf-8").lower().split())
    for needle in (
        "source-free",
        "do not rebuild",
        "gateway.common",
        "find_forbidden_keys",
        "ingest",
        "privacy",
        "normalize",
        "store",
        "export",
        "replay",
        "feed",
        "proof",
        "report",
    ):
        assert needle in text, needle


def test_reason_codes_registry() -> None:
    assert len(reasons.SENSOR_REASON_CODES) == 12
    assert reasons.is_reason("SENSOR_EVENT_REJECTED_PRIVACY")
    proof_invalid = reasons.reason("SENSOR_PROOF_INVALID")
    assert proof_invalid is not None and proof_invalid.severity == "critical"
    assert reasons.decision_for_reason("SENSOR_SCHEMA_VALID") == "sensor_schema_valid"


def test_canonical_vocabularies() -> None:
    assert "unknown" in reasons.EVENT_CATEGORIES
    assert reasons.DEFAULT_PRIVACY_PROFILE == "source_free"
    assert set(reasons.PRIVACY_PROFILES) == {"source_free", "strict", "internal_demo"}
    assert reasons.worst_risk_bucket(("low", "high", "medium")) == "high"
    assert reasons.worst_risk_bucket(("unknown",)) == "unknown"


def test_store_layout_roundtrip(tmp_path: Path) -> None:
    store.init_layout(tmp_path)
    assert store.is_initialized(tmp_path)
    store.save_latest(tmp_path, "metrics.json", {"events_ingested": 3})
    assert store.load_latest(tmp_path, "metrics.json") == {"events_ingested": 3}
    store.save_record(tmp_path, "events", "key1", {"a": 1})
    assert store.load_record(tmp_path, "events", "latest") == {"a": 1}
    summary = store.status_summary(tmp_path)
    assert summary["initialized"] is True
    doc = store.doctor(tmp_path)
    assert doc["state"] in {"sensor_ready", "sensor_schema_valid"}


def test_store_clean_is_confirm_gated(tmp_path: Path) -> None:
    store.init_layout(tmp_path)
    assert store.clean(tmp_path, confirm=False)  # dry run lists targets
    assert store.is_initialized(tmp_path)  # still there
    store.clean(tmp_path, confirm=True)
    assert not store.is_initialized(tmp_path)


def test_signing_boundary_shared() -> None:
    payload = {"event_category": "mcp_tool_call", "risk_bucket": "low"}
    sig = sign_canonical(payload)
    assert verify_signature(payload, sig)
    assert not verify_signature({"event_category": "unknown"}, sig)
    assert find_forbidden_keys(payload) == []
