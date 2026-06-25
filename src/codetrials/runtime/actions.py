"""Stable Runtime action schemas."""

from __future__ import annotations

import uuid
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from codetrials.runtime.sessions import utc_now

ACTION_SCHEMA_VERSION = "runtime-action/0.1"

ActionType = Literal[
    "read_file",
    "write_file",
    "delete_file",
    "move_file",
    "run_command",
    "git_status",
    "git_diff",
    "git_commit",
    "git_push",
    "open_pr",
    "edit_pr_description",
    "install_dependency",
    "network_request",
    "tool_call",
    "read_env",
    "modify_test",
    "modify_ci",
    "modify_dependency",
    "unknown",
]


class RuntimeAction(BaseModel):
    """A normalized pre-action request proposed by an agent or tool wrapper."""

    model_config = ConfigDict(extra="forbid")

    action_id: str = Field(default_factory=lambda: f"act-{uuid.uuid4().hex}")
    session_id: str
    action_type: ActionType
    actor: str
    target: str | None = None
    payload: dict[str, object] = Field(default_factory=dict)
    raw_source: dict[str, object] = Field(default_factory=dict)
    timestamp: str = Field(default_factory=utc_now)
    schema_version: str = ACTION_SCHEMA_VERSION

    def proposed_json(self) -> str:
        """Serialize the original source shape for persistence."""
        return self.model_dump_json(include={"raw_source"}, by_alias=False)

    def normalized_json(self) -> str:
        """Serialize the normalized action shape for persistence."""
        return self.model_dump_json(exclude={"raw_source"}, by_alias=False)
