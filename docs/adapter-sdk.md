# Agent adapter SDK

CodeTrials ships a `shell` adapter that runs a templated command. When you need
tighter integration — a Python client, custom retries, structured metadata — the
adapter SDK lets you write your own with very little code.

## Scaffold one

```bash
codetrials adapter list                 # adapters registered in this env
codetrials adapter new my-agent --out adapters/my_agent.py
```

The generated module subclasses `BaseAgentAdapter` and registers itself.

## Write one by hand

```python
from codetrials.adapters import BaseAgentAdapter, register_adapter
from codetrials.agents.base import AgentContext, AgentOutcome


class MyAgent(BaseAgentAdapter):
    adapter_name = "my-agent"

    def run(self, context: AgentContext) -> AgentOutcome:
        command = self.render_command(context)   # substitutes placeholders
        result = self.execute(command, context)  # runs in the worktree
        return self.outcome(result, metadata={"engine": "my-agent"})


register_adapter("my-agent", MyAgent)
```

`BaseAgentAdapter` provides:

- `render_command(context)` — substitutes `{task_file}`, `{prompt_file}`,
  `{worktree}`, and `{run_id}` into `command_template`.
- `execute(command, context)` — runs the command in the detached worktree with
  the agent's `pass_env` policy and the standard timeout.
- `outcome(result, metadata=…)` — wraps the result with adapter metadata.

## Use it in a suite

```yaml
agents:
  - name: my-agent
    adapter: my-agent
    command_template: [my-agent-cli, --task, "{task_file}"]
```

The adapter module must be importable from the process that runs CodeTrials
(e.g. installed in the environment, or imported by a small runner script).
Unknown adapter names fail fast with the list of registered adapters.
