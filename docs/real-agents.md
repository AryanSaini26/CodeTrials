# Real agent presets

CodeTrials stays vendor-neutral: every integration is still a shell-agent configuration, and every
generated preset is editable. The commands below were reviewed against official documentation on
2026-06-23. Vendor CLIs evolve independently, so check the installed tool's `--help`, authentication,
and permission behavior before using a preset in CI.

Generate one YAML snippet or a complete suite template:

```bash
uv run codetrials agent preset codex
uv run codetrials agent preset all --out examples/suites/real-agents-template.yaml
```

## Generic wrapper

`generic` is the contract for an internal agent: replace `your-agent --task-file` with a command
that blocks until work is finished, edits the current worktree, and exits nonzero on failure. Use
`{task_file}`, `{prompt_file}`, and `{worktree}` only as argument-array placeholders.

## Codex

[Codex non-interactive mode](https://developers.openai.com/codex/noninteractive) documents
`codex exec`; the current CLI accepts `-` to read the prompt from stdin. The preset invokes the
generic `codetrials.agents.stdin_prompt` wrapper, which connects `{prompt_file}` directly to stdin
and then replaces itself with:

```text
codex exec --ephemeral --sandbox workspace-write -
```

This avoids the unverified `--prompt-file` flag, avoids shell interpolation, and ensures the parent
timeout still targets the real Codex process. Review local Codex configuration and use the least
privilege appropriate for the repository.

## Claude Code

The [Claude Code CLI reference](https://docs.anthropic.com/en/docs/claude-code/cli-usage)
documents non-interactive `claude -p`. The editable preset asks Claude to read the generated prompt
file by absolute path. Review the installed version's permission mode before unattended use.

## Cursor CLI

The [Cursor headless guide](https://docs.cursor.com/en/cli/headless) documents `cursor-agent -p`
and requires `--force` for direct modifications in scripts. Cursor CLI is described as beta; its
security and command surface can change, so treat this preset as a starting point.

## OpenHands

The [OpenHands headless guide](https://docs.openhands.dev/usage/how-to/headless-mode) documents
`openhands --headless --file <path>`. Headless mode automatically approves actions, so run it only
with credentials and isolation appropriate for trusted agent execution.

## Credentials and trust boundary

- `pass_env` is the only provider-specific environment allowlist. Known values are redacted from
  persisted command output.
- A Git worktree isolates repository changes; it does not sandbox processes, credentials, network,
  or the host filesystem.
- Prompt contents remain in generated artifact files. CodeTrials never formats prompt text directly
  into a configured command template.
- Pin and re-review vendor CLI versions for reproducible comparisons.
