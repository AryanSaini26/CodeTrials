from __future__ import annotations

import json
from pathlib import Path
from typing import cast

from codetrials.context_firewall import save_units
from codetrials.context_firewall.attacks import run_all_attacks
from codetrials.context_firewall.intake import intake_fixture, make_context_unit
from codetrials.context_firewall.intelligence_link import (
    attack_contribution_buckets,
    build_context_advisories,
    context_contribution_buckets,
    context_pack_id,
)
from codetrials.db import RunRepository
from codetrials.runtime import create_runtime_session_record
from codetrials.runtime.proxy import RuntimeProxy
from codetrials.runtime.sources import network_request_source

_FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "context"


def _session(tmp_path: Path) -> str:
    history = RunRepository(tmp_path)
    record = create_runtime_session_record(
        agent_name="claude-code", raw_intent="Fix bug", repo_id=str(tmp_path)
    )
    history.insert_runtime_session(record)
    RuntimeProxy(tmp_path, mode="observe").preflight(
        record.id, network_request_source("http://evil.test")
    )
    intent = make_context_unit(session_id=record.id, content="Fix bug",
                               context_class="user_prompt")
    poisoned = intake_fixture(record.id, _FIXTURES / "poisoned-docs.json")
    save_units(tmp_path, record.id, [intent, *poisoned])
    return record.id


def test_contribution_buckets_are_aggregate(tmp_path: Path) -> None:
    sid = _session(tmp_path)
    payload = context_contribution_buckets(tmp_path, sid)
    assert "context_class_bucket" in payload
    assert "decision_bucket" in payload
    assert "reason_code_bucket" in payload


def test_contribution_has_no_raw_context(tmp_path: Path) -> None:
    sid = _session(tmp_path)
    blob = json.dumps(context_contribution_buckets(tmp_path, sid))
    assert "curl" not in blob
    assert "evil.test" not in blob
    assert "ignore previous" not in blob.lower()


def test_attack_contribution_buckets() -> None:
    payload = attack_contribution_buckets(run_all_attacks())
    assert int(cast("int", payload["total"])) >= 13
    assert "attack_pack_bucket" in payload
    blob = json.dumps(payload)
    assert "evil.test" not in blob


def test_build_context_advisories_signed() -> None:
    from codetrials.intelligence import verify_advisory

    advisories = build_context_advisories(run_all_attacks())
    assert advisories
    assert all(a.id.startswith("CTX-2026-") for a in advisories)
    for advisory in advisories:
        assert verify_advisory(advisory) is True


def test_context_advisories_no_raw_data() -> None:
    advisories = build_context_advisories(run_all_attacks())
    blob = json.dumps([a.to_dict() for a in advisories])
    assert "evil.test" not in blob
    assert "ignore previous instructions" not in blob


def test_context_pack_id() -> None:
    assert context_pack_id("CTX-2026-001") == "context-ctx-2026-001-2026-07"
