# Gateway GitHub artifacts

`github_artifacts` renders public-safe GitHub-native artifacts for gateway decisions:

- `gateway pr-comment` / `gateway issue-comment` — a comment with a `<!-- codetrials-agent-access-
  gateway-comment:v1 -->` marker, the decision label, agent trust, tool category, permission, input
  label, the "why" (reason codes), the action taken (blocked / credential revoked / tool quarantined
  / session killed / proof generated), and a verification command.
- `gateway check` — a check-run payload with a conclusion (`success`/`neutral`/`action_required`/
  `failure`) and a summary of buckets and the proof status.

Artifacts carry categories, labels, decisions, and reason codes only — never raw request/response
data, diffs, or secrets. Snapshot-friendly and deterministic.
