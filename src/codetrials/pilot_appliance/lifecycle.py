"""Appliance lifecycle commands (Phase 7).

Dry-run/confirm-gated lifecycle scaffolds for the pilot appliance (start, stop, logs, reset). The
default runner **plans** the command only — it never invokes Docker or any daemon. Tests inject a
mocked runner that records an invocation without any process I/O. Reset is destructive and is always
confirm-gated. No secret values are ever printed or persisted.
"""

from __future__ import annotations

from typing import Protocol

from codetrials.pilot_appliance.common import find_forbidden_keys, hash_obj

SCHEMA_VERSION = "1.0"

_COMMANDS: dict[str, list[str]] = {
    "start": ["docker", "compose", "-f", "compose.yaml", "up", "-d"],
    "stop": ["docker", "compose", "-f", "compose.yaml", "down"],
    "logs": ["docker", "compose", "-f", "compose.yaml", "logs", "-f"],
    "reset": ["docker", "compose", "-f", "compose.yaml", "down", "-v"],
}

_DESTRUCTIVE: frozenset[str] = frozenset({"reset"})


class CommandRunner(Protocol):
    """Runs a planned command. Implementations must not perform process I/O in tests."""

    def run(self, action: str, command: list[str]) -> dict[str, object]:
        ...


class PlanRunner:
    """The default runner: plans the command only, never executes it."""

    def run(self, action: str, command: list[str]) -> dict[str, object]:
        return {"executed": False, "planned": True, "runner": "plan"}


def lifecycle(
    action: str,
    *,
    confirm: bool = False,
    runner: CommandRunner | None = None,
    label: str = "local_demo",
) -> dict[str, object]:
    """Plan or run a lifecycle action. Dry-run by default; confirm-gated; never runs Docker."""
    action = action if action in _COMMANDS else "logs"
    command = list(_COMMANDS[action])
    destructive = action in _DESTRUCTIVE
    result: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": label,
        "action": action,
        "destructive": destructive,
        "planned_command_category": _command_category(command),
        "executed": False,
        "mode": "dry_run",
    }
    if action == "logs":
        # logs never mutates; it is always a plan-only preview.
        result["reason"] = "logs is a planned preview; run docker compose logs yourself"
        result["reason_code"] = "PILOT_HEALTH_READY"
        return _finalize(result)
    if not confirm:
        result["reason"] = f"{action} is dry-run; pass --confirm --no-dry-run to run it"
        result["reason_code"] = "PILOT_HEALTH_READY"
        return _finalize(result)
    used = runner or PlanRunner()
    ran = used.run(action, command)
    result["mode"] = "confirm"
    result["executed"] = bool(ran.get("executed", False))
    result["runner_category"] = str(ran.get("runner", "plan"))
    result["reason"] = (
        "confirmed lifecycle action routed through a runner; "
        "the default plan runner performs no process I/O")
    result["reason_code"] = "PILOT_HEALTH_READY"
    return _finalize(result)


def _command_category(command: list[str]) -> str:
    # Represent the command as a source-free category, never a raw shell string with paths.
    verb = command[4] if len(command) > 4 else "unknown"
    return f"docker_compose_{verb}"


def _finalize(result: dict[str, object]) -> dict[str, object]:
    result["artifact_hash"] = hash_obj({k: v for k, v in result.items() if k != "artifact_hash"})
    if find_forbidden_keys(result):
        result["reason_code"] = "PILOT_PRIVACY_VIOLATION"
    return result


def mock_runner(name: str = "mock") -> CommandRunner:
    """Return a mocked runner that records an invocation without any process I/O."""

    class _Mock:
        def run(self, action: str, command: list[str]) -> dict[str, object]:
            return {"executed": True, "planned": True, "runner": name}

    return _Mock()
