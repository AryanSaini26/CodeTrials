# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 3: source-free change record model."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.change.common import find_forbidden_keys
from codetrials.change.record import (
    REQUIRED_FIELDS,
    explain_record,
    ingest_fixture,
    validate_record,
)

_FIX = Path(__file__).resolve().parents[1] / "fixtures" / "change" / "agentic-change.json"


def test_fixture_exists() -> None:
    assert _FIX.is_file()


def test_ingest_is_source_free() -> None:
    record = ingest_fixture(json.loads(_FIX.read_text(encoding="utf-8")))
    assert validate_record(record)["valid"] is True
    assert set(REQUIRED_FIELDS).issubset(record.keys())
    assert find_forbidden_keys(record) == []
    blob = json.dumps(record)
    for leak in ("chg-demo-4821", "sess-demo-alpha", "4821"):
        assert leak not in blob


def test_buckets_and_categories() -> None:
    record = ingest_fixture(json.loads(_FIX.read_text(encoding="utf-8")))
    assert record["change_type_category"] == "bugfix"
    assert record["change_size_bucket"] == "medium"
    assert record["agent_category"] == "claude_code"
    assert record["label"] == "local_demo"


def test_forbidden_input_is_dropped() -> None:
    record = ingest_fixture({"change_id": "x", "diff": "code", "repo_name": "acme/app",
                             "file_path": "/src/a.py"})
    assert "diff" not in record
    assert "repo_name" not in record
    assert find_forbidden_keys(record) == []


def test_validation_rejects_forbidden_key() -> None:
    record = ingest_fixture(json.loads(_FIX.read_text(encoding="utf-8")))
    tampered = {**record, "repo_name": "acme/app"}
    result = validate_record(tampered)
    assert result["valid"] is False
    assert result["reason_code"] == "CHANGE_PRIVACY_VIOLATION"


def test_validation_rejects_bad_enum_and_missing() -> None:
    record = ingest_fixture(json.loads(_FIX.read_text(encoding="utf-8")))
    assert "change_type_category" in validate_record(
        {**record, "change_type_category": "nope"})["invalid"]
    assert validate_record({"change_id": "x"})["missing"]


def test_explain() -> None:
    record = ingest_fixture(json.loads(_FIX.read_text(encoding="utf-8")))
    assert "valid" in explain_record(record).lower()
    assert "source-free" in explain_record(record).lower()
