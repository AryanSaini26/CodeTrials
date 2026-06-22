# Agent command presets

CodeTrials deliberately has one integration contract: the configured process runs with the
evaluation worktree as its current directory, edits that directory, and exits when finished.
`{prompt_file}`, `{task_file}`, and `{worktree}` are substituted as individual arguments. Exact
vendor flags change, so verify every example against the installed CLI's `--help` output.

## Generic shell agent

```yaml
agents:
  - name: internal-agent
    adapter: shell
    command_template: [python, tools/run_agent.py, --task, "{task_file}"]
    pass_env: [INTERNAL_AGENT_TOKEN]
```

The wrapper should read the JSON task file, make changes in its current directory, write useful
progress to stdout/stderr, and return nonzero when it cannot complete the task.

## Codex

The locally verified Codex CLI supports non-interactive `codex exec`, reads a prompt from stdin
when passed `-`, and supports `--cd`, `--ephemeral`, and `--sandbox workspace-write`. Because
CodeTrials intentionally does not invoke an implicit shell, use a tiny reviewed wrapper that reads
the prompt file and passes its contents through stdin:

```python
# tools/run_codex.py
import subprocess, sys
from pathlib import Path

prompt = Path(sys.argv[1]).read_text(encoding="utf-8")
raise SystemExit(subprocess.run(
    ["codex", "exec", "--ephemeral", "--sandbox", "workspace-write", "-"],
    input=prompt, text=True, check=False,
).returncode)
```

```yaml
agents:
  - name: codex
    command_template: [python, tools/run_codex.py, "{prompt_file}"]
```

Run `codex exec --help` for the installed version before adopting this wrapper. Do not use the
dangerous sandbox-bypass option unless CodeTrials itself is running inside a separately hardened
container or ephemeral machine.

## Claude Code

Use a reviewed wrapper around the installed Claude Code non-interactive/print mode. The wrapper
should read `{prompt_file}`, pass the prompt through stdin or the installed version's documented
file mechanism, and propagate the CLI exit code. Confirm current flags with `claude --help`.

```yaml
agents:
  - name: claude
    command_template: [python, tools/run_claude.py, "{prompt_file}"]
    pass_env: [ANTHROPIC_API_KEY]
```

## Cursor-style CLIs

Cursor and similar editor-attached agents vary substantially by release. Wrap the exact installed
command rather than assuming an automation interface:

```yaml
agents:
  - name: cursor-wrapper
    command_template: [python, tools/run_cursor.py, "{task_file}"]
```

The wrapper must block until edits are complete; background-only launches cannot be scored
reliably.

## OpenHands

OpenHands installations may expose a CLI, SDK, or container entrypoint. Put that choice in a local
wrapper and keep CodeTrials vendor-neutral:

```yaml
agents:
  - name: openhands
    command_template: [python, tools/run_openhands.py, "{prompt_file}"]
    pass_env: [LLM_API_KEY]
```

## Safety notes

- `pass_env` variables are the only additional environment values forwarded and are redacted from
  captured output.
- CodeTrials worktrees isolate Git changes but do not sandbox the agent process.
- Keep provider credentials least-privileged and prefer throwaway machines or containers.
- Avoid wrappers that interpolate prompts into shell command strings; use stdin or argument arrays.
