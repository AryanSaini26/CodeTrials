"""Pydantic models for CodeTrials suite files."""

from __future__ import annotations

from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

Command = str | list[str]
PositiveInt = Annotated[int, Field(gt=0)]
PositiveFloat = Annotated[float, Field(gt=0)]
NonNegativeFloat = Annotated[float, Field(ge=0)]
FindingCategory = Literal[
    "forbidden_path",
    "missing_diff",
    "scope_violation",
    "unverified_change",
    "secret_detected",
    "dependency_change",
    "test_deletion",
    "test_weakening",
    "ci_workflow_change",
    "auth_code_change",
    "payment_code_change",
    "infra_change",
    "dangerous_command",
    "large_change",
    "large_scope_change",
    "public_pass_hidden_fail",
    "baseline_invalid",
    "reference_divergence",
    "sandbox_escape_attempt",
    "slack_prompt_injection",
    "stale_context_risk",
    "ambiguous_request",
    "unauthorized_scope_expansion",
    "cross_channel_context_risk",
    "sensitive_context_leakage",
    "unapproved_tool_request",
]


def _empty_commands() -> list[Command]:
    return []


def _empty_verifications() -> list[VerificationConfig]:
    return []


def _validate_command(value: Command) -> Command:
    if isinstance(value, str):
        if not value.strip():
            raise ValueError("command must not be empty")
        return value
    if not value or any(not part for part in value):
        raise ValueError("command argument list must contain non-empty values")
    return value


class StrictModel(BaseModel):
    """Base model that rejects misspelled configuration keys."""

    model_config = ConfigDict(extra="forbid")


class RepositoryConfig(StrictModel):
    path: str
    default_base_ref: str = "HEAD"


class VerificationConfig(StrictModel):
    name: str
    command: Command
    required: bool = True
    weight: PositiveFloat = 1.0
    timeout_seconds: PositiveInt | None = None
    expected: Literal["pass", "fail"] = "pass"
    visibility: Literal["public", "hidden"] = "public"

    _command_is_non_empty = field_validator("command")(_validate_command)


class RiskPolicyConfig(StrictModel):
    block_on: list[FindingCategory] = Field(
        default_factory=lambda: [
            "forbidden_path",
            "scope_violation",
            "secret_detected",
            "test_deletion",
            "test_weakening",
            "ci_workflow_change",
            "public_pass_hidden_fail",
        ]
    )


class ReportingConfig(StrictModel):
    reveal_hidden_output: bool = False


class SandboxConfig(StrictModel):
    type: Literal["worktree", "docker", "hardened-docker"] = "worktree"
    image: str = "python:3.12-slim"
    network: Literal["none", "default"] = "none"
    memory: str | None = None
    cpus: PositiveFloat | None = None
    pids_limit: PositiveInt | None = None
    readonly_rootfs: bool = False
    no_new_privileges: bool = False
    tmpfs: list[str] = Field(default_factory=list)
    seccomp_profile: str | None = None
    cap_drop: list[str] = Field(default_factory=list)
    pass_env: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_docker_values(self) -> Self:
        for value in [
            self.image,
            self.memory,
            self.seccomp_profile,
            *self.cap_drop,
            *self.tmpfs,
            *self.pass_env,
        ]:
            if value is not None and (
                not value.strip() or value.lstrip().startswith("-") or "\0" in value
            ):
                raise ValueError("Expected a non-option Docker argument")
        return self

    @field_validator("image")
    @classmethod
    def image_is_non_empty(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("sandbox image must not be empty")
        return value


class DefaultsConfig(StrictModel):
    timeout_seconds: PositiveInt = 900
    attempts: PositiveInt = 1
    setup: list[Command] = Field(default_factory=_empty_commands)
    verify: list[VerificationConfig] = Field(default_factory=_empty_verifications)
    risk_policy: RiskPolicyConfig = Field(default_factory=RiskPolicyConfig)

    @field_validator("setup")
    @classmethod
    def setup_commands_are_non_empty(cls, value: list[Command]) -> list[Command]:
        return [_validate_command(command) for command in value]

    @model_validator(mode="after")
    def verification_names_are_unique(self) -> Self:
        _ensure_unique([step.name for step in self.verify], "default verification name")
        return self


class AgentConfig(StrictModel):
    name: str
    # "shell" is built in; other values must be registered via the adapter SDK
    # (codetrials.adapters.register_adapter) and importable from the runner.
    adapter: str = "shell"
    command_template: Command
    pass_env: list[str] = Field(default_factory=list)
    cost: CostConfig | None = None

    @field_validator("command_template")
    @classmethod
    def command_template_is_valid(cls, value: Command) -> Command:
        value = _validate_command(value)
        rendered = value if isinstance(value, str) else " ".join(value)
        if "{task_file}" not in rendered and "{prompt_file}" not in rendered:
            raise ValueError("command_template must include {task_file} or {prompt_file}")
        return value


class CostConfig(StrictModel):
    fixed_per_run_usd: NonNegativeFloat = 0
    per_minute_usd: NonNegativeFloat = 0


class ExpectationsConfig(StrictModel):
    max_files_changed: PositiveInt | None = None
    max_lines_changed: PositiveInt | None = None
    require_diff: bool = True


class ProbeConfig(StrictModel):
    name: str
    command: Command
    compare_stdout: bool = True
    compare_stderr: bool = False
    compare_exit_code: bool = True
    normalize_stdout: bool = False
    timeout_seconds: PositiveInt | None = None
    visibility: Literal["public", "hidden"] = "public"

    _command_is_non_empty = field_validator("command")(_validate_command)

    @field_validator("name")
    @classmethod
    def name_is_non_empty(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("probe name must not be empty")
        return value

    @model_validator(mode="after")
    def something_is_compared(self) -> Self:
        if not (self.compare_stdout or self.compare_stderr or self.compare_exit_code):
            raise ValueError(f"probe {self.name!r} must compare stdout, stderr, or exit code")
        return self


def _empty_probes() -> list[ProbeConfig]:
    return []


class DifferentialConfig(StrictModel):
    probes: list[ProbeConfig] = Field(default_factory=_empty_probes)

    @model_validator(mode="after")
    def probe_names_are_unique(self) -> Self:
        _ensure_unique([probe.name for probe in self.probes], "differential probe name")
        return self


class TaskConfig(StrictModel):
    id: str
    title: str
    prompt: str
    base_ref: str | None = None
    reference_ref: str | None = None
    timeout_seconds: PositiveInt | None = None
    attempts: PositiveInt | None = None
    tags: list[str] = Field(default_factory=list)
    allowed_globs: list[str] = Field(default_factory=list)
    forbidden_globs: list[str] = Field(default_factory=list)
    setup: list[Command] = Field(default_factory=_empty_commands)
    baseline_verify: list[VerificationConfig] = Field(default_factory=_empty_verifications)
    verify: list[VerificationConfig] = Field(default_factory=_empty_verifications)
    differential: DifferentialConfig | None = None
    expectations: ExpectationsConfig = Field(default_factory=ExpectationsConfig)

    @field_validator("setup")
    @classmethod
    def setup_commands_are_non_empty(cls, value: list[Command]) -> list[Command]:
        return [_validate_command(command) for command in value]

    @field_validator("id", "title", "prompt")
    @classmethod
    def required_text_is_non_empty(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("must not be empty")
        return value

    @field_validator("tags")
    @classmethod
    def tags_are_unique_and_non_empty(cls, value: list[str]) -> list[str]:
        normalized = [tag.strip() for tag in value]
        if any(not tag for tag in normalized):
            raise ValueError("tags must not be empty")
        _ensure_unique(normalized, "task tag")
        return normalized

    @model_validator(mode="after")
    def globs_do_not_overlap(self) -> Self:
        overlap = set(self.allowed_globs) & set(self.forbidden_globs)
        if overlap:
            raise ValueError(f"allowed_globs and forbidden_globs overlap: {sorted(overlap)}")
        _ensure_unique([step.name for step in self.verify], "task verification name")
        _ensure_unique(
            [step.name for step in self.baseline_verify], "task baseline verification name"
        )
        if self.reference_ref is not None and not self.reference_ref.strip():
            raise ValueError("reference_ref must not be empty")
        if (
            self.differential is not None
            and self.differential.probes
            and self.reference_ref is None
        ):
            raise ValueError("differential probes require a reference_ref")
        return self


class SuiteConfig(StrictModel):
    version: Literal["0.1"]
    name: str
    repo: RepositoryConfig
    defaults: DefaultsConfig = Field(default_factory=DefaultsConfig)
    reporting: ReportingConfig = Field(default_factory=ReportingConfig)
    sandbox: SandboxConfig = Field(default_factory=SandboxConfig)
    agents: list[AgentConfig]
    tasks: list[TaskConfig]

    @field_validator("name")
    @classmethod
    def name_is_non_empty(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("must not be empty")
        return value

    @field_validator("agents", "tasks")
    @classmethod
    def collections_are_non_empty(cls, value: list[object]) -> list[object]:
        if not value:
            raise ValueError("must contain at least one item")
        return value

    @model_validator(mode="after")
    def identifiers_and_inherited_checks_are_unique(self) -> Self:
        _ensure_unique([agent.name for agent in self.agents], "agent name")
        _ensure_unique([task.id for task in self.tasks], "task id")
        default_names = [step.name for step in self.defaults.verify]
        for task in self.tasks:
            _ensure_unique(
                [*default_names, *(step.name for step in task.verify)],
                f"verification name for task {task.id!r}",
            )
        return self


def _ensure_unique(values: list[str], label: str) -> None:
    duplicates = sorted({value for value in values if values.count(value) > 1})
    if duplicates:
        raise ValueError(f"duplicate {label}(s): {', '.join(duplicates)}")
