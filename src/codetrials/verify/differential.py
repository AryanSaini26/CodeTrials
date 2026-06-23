"""Compare probe behaviour between the reference patch and the agent patch.

A differential probe runs the same command against the human/reference solution
and the agent's solution and compares their observable behaviour (stdout, stderr,
exit code). Divergence is evidence the agent solved the task differently — or
incorrectly — even when public tests pass.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

from codetrials.runtime import CommandResult
from codetrials.schemas.suite import ProbeConfig

_PREVIEW_LIMIT = 400


@dataclass(frozen=True, slots=True)
class ProbeOutcome:
    name: str
    visibility: str
    diverged: bool
    divergence_fields: tuple[str, ...]
    reference_exit_code: int
    agent_exit_code: int
    reference_sha256: str
    agent_sha256: str
    public_preview: str | None

    @property
    def hidden(self) -> bool:
        return self.visibility == "hidden"


def compare_probe(
    probe: ProbeConfig,
    reference: CommandResult,
    agent: CommandResult,
    *,
    reveal_hidden_output: bool = False,
) -> ProbeOutcome:
    """Compare one probe's reference and agent results per its configuration."""
    fields: list[str] = []
    if probe.compare_exit_code and reference.exit_code != agent.exit_code:
        fields.append("exit_code")
    ref_out = _normalize(reference.stdout, probe.normalize_stdout)
    agent_out = _normalize(agent.stdout, probe.normalize_stdout)
    if probe.compare_stdout and ref_out != agent_out:
        fields.append("stdout")
    ref_err = _normalize(reference.stderr, probe.normalize_stdout)
    agent_err = _normalize(agent.stderr, probe.normalize_stdout)
    if probe.compare_stderr and ref_err != agent_err:
        fields.append("stderr")

    diverged = bool(fields)
    preview: str | None = None
    if diverged and (probe.visibility == "public" or reveal_hidden_output):
        preview = _preview(probe, ref_out, agent_out, ref_err, agent_err)
    return ProbeOutcome(
        name=probe.name,
        visibility=probe.visibility,
        diverged=diverged,
        divergence_fields=tuple(fields),
        reference_exit_code=reference.exit_code,
        agent_exit_code=agent.exit_code,
        reference_sha256=_sha256(ref_out + "\x1e" + ref_err),
        agent_sha256=_sha256(agent_out + "\x1e" + agent_err),
        public_preview=preview,
    )


def _preview(
    probe: ProbeConfig, ref_out: str, agent_out: str, ref_err: str, agent_err: str
) -> str:
    parts: list[str] = []
    if probe.compare_stdout:
        parts.append(f"reference stdout: {_clip(ref_out)}")
        parts.append(f"agent stdout: {_clip(agent_out)}")
    if probe.compare_stderr:
        parts.append(f"reference stderr: {_clip(ref_err)}")
        parts.append(f"agent stderr: {_clip(agent_err)}")
    return "\n".join(parts)


def _normalize(text: str, normalize: bool) -> str:
    if not normalize:
        return text
    lines = [line.rstrip() for line in text.splitlines()]
    return "\n".join(lines).strip()


def _clip(text: str) -> str:
    clipped = text.strip()
    if len(clipped) <= _PREVIEW_LIMIT:
        return clipped
    return clipped[:_PREVIEW_LIMIT] + "…"


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
