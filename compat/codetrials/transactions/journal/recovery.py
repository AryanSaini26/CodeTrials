"""Crash and corrupt-journal recovery planning without silent repair."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.transactions.journal.integrity import verify_journal
from codetrials.transactions.journal.schema import JournalEvent


def recover_after_crash(events: list[JournalEvent]) -> dict[str, object]:
    verification = verify_journal(events)
    if not verification.valid:
        return {
            "status": "manual_recovery_required",
            "safe_sequence": 0,
            "reason_codes": ["TRANSACTION_JOURNAL_CORRUPT"],
        }
    return {
        "status": "recovery_ready",
        "safe_sequence": len(events),
        "head_hash": verification.head_hash,
        "next_action": "deterministic_replay",
        "reason_codes": ["TRANSACTION_COORDINATOR_RECOVERY_READY"],
    }


def inspect_corruption(path: Path) -> dict[str, object]:
    safe_lines = 0
    if not path.exists() or path.is_symlink():
        return {
            "status": "manual_recovery_required",
            "safe_lines": 0,
            "reason_codes": ["TRANSACTION_JOURNAL_CORRUPT"],
        }
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            value: object = json.loads(line)
            if not isinstance(value, dict):
                break
            JournalEvent.model_validate(value)
            safe_lines += 1
        except (json.JSONDecodeError, ValueError):
            break
    return {
        "status": "corruption_detected",
        "safe_lines": safe_lines,
        "repair_applied": False,
        "recommended_action": "copy verified prefix and require operator confirmation",
        "reason_codes": ["TRANSACTION_JOURNAL_CORRUPT"],
    }
