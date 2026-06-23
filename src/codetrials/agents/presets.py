"""Editable shell-agent YAML presets based on reviewed vendor CLI contracts."""

from __future__ import annotations

from dataclasses import dataclass

import yaml


@dataclass(frozen=True, slots=True)
class AgentPreset:
    name: str
    command_template: tuple[str, ...]
    pass_env: tuple[str, ...]
    documentation: str
    caveat: str


_PRESETS: dict[str, AgentPreset] = {
    "generic": AgentPreset(
        name="generic",
        command_template=("your-agent", "--task-file", "{task_file}"),
        pass_env=(),
        documentation="https://github.com/AryanSaini26/CodeTrials/blob/main/docs/real-agents.md",
        caveat="Replace the executable and arguments with your agent's documented interface.",
    ),
    "codex": AgentPreset(
        name="codex",
        command_template=(
            "python",
            "-m",
            "codetrials.agents.stdin_prompt",
            "{prompt_file}",
            "--",
            "codex",
            "exec",
            "--ephemeral",
            "--sandbox",
            "workspace-write",
            "-",
        ),
        pass_env=("CODEX_API_KEY",),
        documentation="https://developers.openai.com/codex/noninteractive",
        caveat="Verified 2026-06-23: codex exec accepts '-' to read the prompt from stdin.",
    ),
    "claude": AgentPreset(
        name="claude",
        command_template=(
            "claude",
            "-p",
            "Read and follow the task instructions in {prompt_file}",
        ),
        pass_env=("ANTHROPIC_API_KEY",),
        documentation="https://docs.anthropic.com/en/docs/claude-code/cli-usage",
        caveat="Verified 2026-06-23 against Claude Code print mode; review permissions locally.",
    ),
    "cursor": AgentPreset(
        name="cursor",
        command_template=(
            "cursor-agent",
            "-p",
            "--force",
            "--output-format",
            "text",
            "Read and follow the task instructions in {prompt_file}",
        ),
        pass_env=("CURSOR_API_KEY",),
        documentation="https://docs.cursor.com/en/cli/headless",
        caveat="Verified 2026-06-23; Cursor CLI is beta and --force enables direct edits.",
    ),
    "openhands": AgentPreset(
        name="openhands",
        command_template=("openhands", "--headless", "--file", "{prompt_file}"),
        pass_env=("LLM_API_KEY", "LLM_MODEL", "LLM_BASE_URL"),
        documentation="https://docs.openhands.dev/usage/how-to/headless-mode",
        caveat="Verified 2026-06-23; headless mode auto-approves actions. Use trusted isolation.",
    ),
}


def preset_names() -> tuple[str, ...]:
    return tuple(_PRESETS)


def render_preset(name: str) -> str:
    if name == "all":
        selected = tuple(_PRESETS.values())
        payload = _complete_suite(selected)
    else:
        try:
            preset = _PRESETS[name]
        except KeyError as error:
            choices = ", ".join((*_PRESETS, "all"))
            raise ValueError(f"unknown preset {name!r}; choose one of: {choices}") from error
        selected = (preset,)
        payload = {"agents": [_agent_payload(preset)]}
    header = (
        "# Editable CodeTrials preset generated from CLI contracts reviewed 2026-06-23.\n"
        "# Vendor CLIs change; run each tool's --help and review permissions before use.\n"
        + "".join(
            f"# {preset.name}: {preset.caveat} Docs: {preset.documentation}\n"
            for preset in selected
        )
    )
    return header + yaml.safe_dump(payload, sort_keys=False, width=100)


def _agent_payload(preset: AgentPreset) -> dict[str, object]:
    return {
        "name": preset.name,
        "adapter": "shell",
        "command_template": list(preset.command_template),
        "pass_env": list(preset.pass_env),
    }


def _complete_suite(presets: tuple[AgentPreset, ...]) -> dict[str, object]:
    agents: list[dict[str, object]] = []
    for preset in presets:
        agents.append(_agent_payload(preset))
    return {
        "version": "0.1",
        "name": "real-agent-comparison",
        "repo": {"path": ".", "default_base_ref": "HEAD"},
        "defaults": {"attempts": 3, "timeout_seconds": 1800},
        "agents": agents,
        "tasks": [
            {
                "id": "edit-me",
                "title": "Replace with a repository task",
                "prompt": "Describe the change the agents should implement.",
                "tags": ["bugfix"],
                "allowed_globs": ["src/**", "tests/**"],
                "verify": [
                    {
                        "name": "tests",
                        "command": ["uv", "run", "pytest"],
                        "required": True,
                    }
                ],
                "expectations": {"max_files_changed": 8, "max_lines_changed": 300},
            }
        ],
    }
