# Enterprise audit log (v2.3)

`codetrials enterprise audit-log build` produces an append-only, hash-chained JSONL audit log.

## Event model

Each event carries `event_id`, `event_type` (audit-event category), `timestamp`, `actor_hash`,
`target_hash`, `decision`, `reason_codes`, `evidence_hash`, `prev_hash`, and `event_hash`.

## Integrity

`event_hash` is computed over the event content; `prev_hash` links to the previous event's
`event_hash`. `audit-log verify` recomputes both, so any tamper, reorder, or deletion — including
of the last event — is detected.

## Privacy

Only categories, hashes, decisions, and reason codes are stored. No actor names, repo names,
raw event bodies, or secrets.
