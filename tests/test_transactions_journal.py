from __future__ import annotations

import json
from pathlib import Path

import pytest

from codetrials.transactions.journal import (
    DurableTransactionJournal,
    replay_journal,
    verify_journal,
)
from codetrials.transactions.journal.compaction import build_compaction_record
from codetrials.transactions.journal.recovery import inspect_corruption, recover_after_crash
from codetrials.transactions.journal.snapshots import build_snapshot, verify_snapshot


def _journal(tmp_path: Path) -> DurableTransactionJournal:
    return DurableTransactionJournal(tmp_path / "transaction.jsonl", "transaction-1")


def test_append_hash_chain_snapshot_and_deterministic_replay(tmp_path: Path) -> None:
    journal = _journal(tmp_path)
    journal.append(
        "intent_recorded",
        occurred_at="2026-08-01T12:00:00Z",
        plan_hash="sha256:plan",
        payload={"transaction_state": "planning", "persisted_decision": "template_release"},
    )
    journal.append(
        "step_executed",
        occurred_at="2026-08-01T12:00:01Z",
        plan_hash="sha256:plan",
        step_id="ci",
        participant_id="ci-fixture",
        payload={"transaction_state": "committing", "step_state": "executing"},
    )
    events = journal.read()
    verification = verify_journal(events)
    assert verification.valid
    assert events[1].previous_hash == events[0].event_hash
    replay = replay_journal(events)
    assert replay.transaction_state == "committing"
    assert replay.step_states == {"ci": "executing"}
    assert replay.llm_calls == 0
    snapshot = build_snapshot(
        events,
        transaction_state=replay.transaction_state,
        step_states=replay.step_states,
        created_at="2026-08-01T12:00:02Z",
    )
    assert verify_snapshot(snapshot, events)


def test_tamper_reorder_and_truncation_detected(tmp_path: Path) -> None:
    journal = _journal(tmp_path)
    for event_type in ("intent_recorded", "plan_compiled", "plan_approved"):
        journal.append(
            event_type,  # type: ignore[arg-type]
            occurred_at="2026-08-01T12:00:00Z",
            plan_hash="sha256:plan",
        )
    events = journal.read()
    assert not verify_journal([events[1], events[0], events[2]]).valid
    tampered = events[1].model_copy(update={"plan_hash": "sha256:tampered"})
    assert not verify_journal([events[0], tampered, events[2]]).valid
    assert verify_journal(events[:2]).valid
    assert verify_journal(events[:2]).head_hash != verify_journal(events).head_hash


def test_crash_recovery_compaction_and_corrupt_line_tooling(tmp_path: Path) -> None:
    journal = _journal(tmp_path)
    journal.append(
        "intent_recorded",
        occurred_at="2026-08-01T12:00:00Z",
        plan_hash="sha256:plan",
    )
    events = journal.read()
    assert recover_after_crash(events)["next_action"] == "deterministic_replay"
    compacted = build_compaction_record(events, retain_tail=0)
    assert compacted["destructive_compaction"] is False
    assert compacted["verification_history_preserved"] is True
    with journal.path.open("a", encoding="utf-8") as handle:
        handle.write('{"partial":')
    result = inspect_corruption(journal.path)
    assert result["safe_lines"] == 1
    assert result["repair_applied"] is False
    with pytest.raises(ValueError, match="corrupt journal line"):
        journal.read()


def test_journal_rejects_private_payload(tmp_path: Path) -> None:
    journal = _journal(tmp_path)
    with pytest.raises(ValueError, match="private fields"):
        journal.append(
            "intent_recorded",
            occurred_at="2026-08-01T12:00:00Z",
            plan_hash="sha256:plan",
            payload={"raw_http_body": "private"},
        )
    assert not journal.path.exists()


def test_jsonl_is_canonical_and_flushed(tmp_path: Path) -> None:
    journal = _journal(tmp_path)
    event = journal.append(
        "intent_recorded",
        occurred_at="2026-08-01T12:00:00Z",
        plan_hash="sha256:plan",
    )
    line = journal.path.read_text(encoding="utf-8")
    assert line.endswith("\n")
    assert json.loads(line)["event_hash"] == event.event_hash
