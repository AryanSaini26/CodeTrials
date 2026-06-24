# Telemetry (anonymous, opt-in)

CodeTrials can send **anonymous, opt-in** product telemetry so the project can
see which features are used. It is **disabled by default** and never carries your
code.

```bash
codetrials telemetry status
codetrials telemetry enable
codetrials telemetry disable
codetrials telemetry preview   # shows the exact payload that would be sent
```

## What is collected (only when enabled)

| Field | Example |
|---|---|
| `event` | `run_completed` |
| `anonymous_install_id` | `anon-<random>` (generated locally) |
| `codetrials_version` | `0.5.0` |
| `os` | `darwin` |
| `python_version` | `3.12` |
| `command_name` | `run` |
| `outcome` | `success` / `failure` |
| `duration_bucket` | `5-30s` (bucketed, never exact) |
| `feature_flags` | list of enabled features |

Events: `install_started`, `init_completed`, `suite_validated`, `run_completed`,
`report_exported`, `github_action_used`, `policy_blocked`, `dashboard_opened`,
`error_category`.

## What is never collected

Source code, diffs, patches, prompts, logs, agent output, secrets, file paths,
repo names, GitHub usernames, organization names, or email addresses. These field
names are **rejected** by the allowlist — a payload containing any of them raises
an error before anything is sent.

`codetrials telemetry preview` prints the complete set of fields, so you can see
exactly what would leave your machine before enabling.
