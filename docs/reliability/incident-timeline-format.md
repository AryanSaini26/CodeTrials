# Incident Timeline Format

Incident timelines contain ordered public-safe events with:

- `event_id`;
- ISO timestamp;
- event category;
- source category;
- public-safe summary;
- artifact hash.

Timeline events are sorted by timestamp and stable identifier. Summaries are redacted before
persistence. The format deliberately avoids raw monitor payloads, stack traces, repository paths,
customer identifiers, and provider-private fields.

The timeline is useful for review and demo replay, but it is only as complete as the sanitized
inputs provided to CodeTrials.

