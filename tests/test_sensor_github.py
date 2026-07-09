# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 4: GitHub webhook sensor ingestion, signatures, dedup."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.sensor.common import find_forbidden_keys
from codetrials.sensor.github import (
    ingest_fixture,
    normalize_event,
    render_report,
    signed_fixture,
    verify_fixture_signature,
)

_FIX = Path(__file__).resolve().parents[1] / "fixtures" / "sensor" / "github"


def _load(name: str) -> object:
    return json.loads((_FIX / name).read_text(encoding="utf-8"))


def test_fixtures_exist() -> None:
    for name in ("agent-pr-opened.json", "check-run-completed.json", "signed-webhook.json"):
        assert (_FIX / name).is_file()


def test_ingest_normalizes_and_dedupes() -> None:
    result = ingest_fixture(_load("agent-pr-opened.json"))
    assert result["event_count"] == 2  # 3 deliveries, 1 duplicate dropped
    assert result["duplicate_count"] == 1
    assert result["state"] == "sensor_event_ingested"
    categories = {e["event_category"] for e in result["events"]}
    assert categories == {"github_pr_event"}


def test_all_event_types_map_to_categories() -> None:
    for event_type, expected in (
        ("pull_request", "github_pr_event"),
        ("check_run", "github_check_event"),
        ("workflow_run", "github_workflow_event"),
        ("push", "github_webhook_event"),
        ("installation", "github_webhook_event"),
    ):
        event = normalize_event({"delivery_id": "x", "event_type": event_type})
        assert event["event_category"] == expected


def test_output_is_source_free() -> None:
    result = ingest_fixture(_load("agent-pr-opened.json"))
    assert find_forbidden_keys(result) == []
    blob = json.dumps(result)
    for leak in ("agent-alpha", "d-1001", "reviewer-1", "octo"):
        assert leak not in blob


def test_signature_valid_and_invalid() -> None:
    fixture = _load("signed-webhook.json")
    assert verify_fixture_signature(fixture)["valid"] is True

    tampered = {**fixture, "payload": {**fixture["payload"], "action": "closed"}}
    assert verify_fixture_signature(tampered)["valid"] is False

    bad_sig = {**fixture, "signature": "sha256=deadbeef"}
    assert verify_fixture_signature(bad_sig)["valid"] is False


def test_signed_fixture_roundtrip() -> None:
    payload = {"delivery_id": "z", "event_type": "pull_request", "action": "opened"}
    fixture = signed_fixture(payload)
    assert verify_fixture_signature(fixture)["valid"] is True


def test_malformed_payload_is_unknown() -> None:
    result = ingest_fixture("not a webhook")
    assert result["event_count"] == 1
    assert result["events"][0]["event_category"] == "unknown"


def test_report_excludes_forbidden_data() -> None:
    result = ingest_fixture(_load("check-run-completed.json"))
    html = render_report(result)
    assert "Source-free" in html
    for leak in ("agent-beta", "ci-bot", "d-2001"):
        assert leak not in html
