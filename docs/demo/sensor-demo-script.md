# Sensor demo script

A security/platform team wants to understand what an AI coding agent did without collecting private
code or prompts.

```bash
uv run codetrials sensor init
uv run codetrials sensor schema export --out schema.json
uv run codetrials sensor privacy policy init --profile source-free --out policy.yaml
uv run codetrials sensor github ingest-fixture --from fixtures/sensor/github/agent-pr-opened.json
uv run codetrials sensor mcp ingest-fixture --from fixtures/sensor/mcp/tool-call-stream.json
uv run codetrials sensor ci ingest-fixture --from fixtures/sensor/ci/github-actions-runs.json
uv run codetrials sensor run --mode fixture --agent claude_code --command "pytest"
uv run codetrials sensor normalize
uv run codetrials sensor privacy check --events .codetrials/sensor/latest/agent-traces.jsonl --policy policy.yaml
uv run codetrials sensor store --events .codetrials/sensor/latest/agent-traces.jsonl
uv run codetrials sensor export --format otlp-json
uv run codetrials sensor replay --from .codetrials/sensor/latest/sensor-event-store.jsonl
uv run codetrials sensor feed gateway
uv run codetrials sensor proof latest
uv run codetrials sensor proof verify .codetrials/sensor/latest/sensor-proof.json
uv run codetrials sensor report --out sensor-report.html
```

The proof is source-free and independently verifiable. Demo data is local only — not production,
customer, or real telemetry.
