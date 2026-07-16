# v4.3 progress

Status legend: `not_started` · `in_progress` · `completed` · `blocked`.

## Phase 0 — foundations (T001–005)

| Ticket | Status | Files | Tests | Verify | Completed |
| --- | --- | --- | --- | --- | --- |
| 001 audit / integration map | completed | `docs/v4.3/integration-map.md` | — | doc review | 2026-07-16 |
| 002 product RFC | completed | `docs/v4.3/product-rfc.md` | — | doc review | 2026-07-16 |
| 003 storage layout | completed | `exchange/store.py` (v4.3 dirs) | `test_v43_foundation.py` | `pytest -k v43_foundation` | 2026-07-16 |
| 004 reason-code registry | completed | `exchange/reasons.py` (V43 codes) | `test_v43_foundation.py` | `pytest -k v43_foundation` | 2026-07-16 |
| 005 scope-guard + readiness skeleton | completed | `exchange/scope.py`, `release/v4_3.py`, `cli.py` | `test_v43_foundation.py` | `codetrials v4.3 scope-check` | 2026-07-16 |

## Phases 1–9

All `not_started` — see [implementation-plan](implementation-plan.md). This file is updated after
every ticket with files changed, tests added, verification commands, known limitations, and the
completion date.

## Known limitations (running)

- Ed25519 is vendored pure-Python (RFC 8032 reference): correct and deterministic, **not
  constant-time**, labelled development/pilot signing only — not for production key custody.
- Commercial proof is human field work; readiness reports it as warnings and never fabricates it.
