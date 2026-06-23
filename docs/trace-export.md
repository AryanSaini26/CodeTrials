# Trace export

Every attempt records a JSONL trace. `codetrials trace export` converts it to
standard observability formats so you can view runs in existing tooling.

```bash
codetrials trace export latest --format jsonl --out traces.jsonl
codetrials trace export latest --format otlp-json --out otel.json
codetrials trace export latest --format chrome-trace --out trace.json
```

Without `--out`, the export is printed to stdout.

## Formats

- **jsonl** — the canonical CodeTrials trace, unchanged. This is the source of
  truth; the other formats are derived views.
- **otlp-json** — an OpenTelemetry OTLP/JSON `resourceSpans` document. Each trace
  event becomes a span; command/verification/session-finished events carry their
  real duration, others are zero-length. Span attributes carry redacted metadata
  (`codetrials.run_id`, `data.*`).
- **chrome-trace** — a Chrome Trace Event file. Open it in `chrome://tracing` or
  Perfetto. Duration events use `ph: "X"`; instantaneous events use `ph: "i"`.

## Event-to-span mapping

| CodeTrials event | Span / phase |
|---|---|
| `session_started` / `session_finished` | run boundary |
| `command_started` / `command_finished` | setup/agent command (with duration) |
| `verify_command_*` / `verification_finished` | verification |
| `diff_captured`, `changed_file` | diff capture |
| `finding`, `secret_detected` | risk events |
| `score_calculated` | scoring |

## Safety

Traces contain only redacted metadata and artifact paths — never stdout/stderr
or secrets. Export passes that metadata through unchanged and never reads hidden
verification output, so exported traces are safe to share.
