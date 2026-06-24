"""Generate a starter module for a custom agent adapter."""

from __future__ import annotations

import re

_NAME_PATTERN = re.compile(r"\A[a-z][a-z0-9-]*\Z")

_TEMPLATE = '''\
"""Custom CodeTrials agent adapter: {name}."""

from __future__ import annotations

from codetrials.adapters import BaseAgentAdapter, register_adapter
from codetrials.agents.base import AgentContext, AgentOutcome


class {class_name}(BaseAgentAdapter):
    adapter_name = "{name}"

    def run(self, context: AgentContext) -> AgentOutcome:
        # Build the command from the agent's command_template. Available
        # placeholders: {{prompt_file}}, {{task_file}}, {{worktree}}, {{run_id}}.
        command = self.render_command(context)
        # Run it inside the detached worktree with the configured env policy.
        result = self.execute(command, context)
        # Return the result; attach any adapter-specific metadata you like.
        return self.outcome(result, metadata={{"engine": "{name}"}})


# Importing this module registers the adapter. Reference it in suite YAML with
# `adapter: {name}` once it is importable from your runner process.
register_adapter("{name}", {class_name})
'''


def adapter_class_name(name: str) -> str:
    parts = [part for part in re.split(r"[-_]", name) if part]
    return "".join(part.capitalize() for part in parts) + "Adapter"


def render_adapter_template(name: str) -> str:
    """Return Python source scaffolding a new adapter named ``name``."""
    if not _NAME_PATTERN.match(name):
        raise ValueError(
            f"adapter name {name!r} must be lowercase letters, digits, and dashes"
        )
    return _TEMPLATE.format(name=name, class_name=adapter_class_name(name))
