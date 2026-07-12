# GitHub App Permissions

The v3.4 GitHub App helper emits least-privilege permission profiles for pilot setup.

| Profile | Purpose | Added write permission |
| --- | --- | --- |
| `observe-only` | Local assurance artifacts only | none |
| `comment-only` | Confirm-gated PR comment publishing | pull requests |
| `check-required` | Confirm-gated check-run publishing | checks |
| `strict-gate` | CI gate pilots with previews | pull requests and checks |

The app manifest stores configuration and environment variable names, not private key material,
webhook secret values, tokens, source, diffs, prompts, logs, or raw payloads.

Live publishing is dry-run by default. A real external action requires `--confirm` and a configured
transport. Tests use fixtures/mocks only.
