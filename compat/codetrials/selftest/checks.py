"""Individual health checks for ``codetrials self-test``."""

from __future__ import annotations

import importlib
import shutil
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

_REQUIRED_PYTHON = (3, 12)
_CORE_MODULES = (
    "codetrials.orchestrator",
    "codetrials.cli",
    "codetrials.adapters",
    "codetrials.recorder",
    "codetrials.cost",
    "codetrials.pr",
    "codetrials.regression",
    "codetrials.review",
    "codetrials.benchmark",
    "codetrials.queue",
)


@dataclass(frozen=True, slots=True)
class CheckResult:
    name: str
    status: str  # "ok", "warn", or "fail"
    detail: str

    @property
    def ok(self) -> bool:
        return self.status != "fail"


def check_python_version() -> CheckResult:
    actual = sys.version_info
    if actual[:2] >= _REQUIRED_PYTHON:
        return CheckResult("python", "ok", f"Python {actual.major}.{actual.minor}")
    required = f"{_REQUIRED_PYTHON[0]}.{_REQUIRED_PYTHON[1]}"
    return CheckResult(
        "python",
        "fail",
        f"Python {actual.major}.{actual.minor} < required {required}",
    )


def check_git_available() -> CheckResult:
    path = shutil.which("git")
    if path:
        return CheckResult("git", "ok", path)
    return CheckResult("git", "fail", "git not found on PATH (required)")


def check_core_imports() -> CheckResult:
    failures: list[str] = []
    for module in _CORE_MODULES:
        try:
            importlib.import_module(module)
        except Exception as error:
            failures.append(f"{module}: {error}")
    if failures:
        return CheckResult("imports", "fail", "; ".join(failures))
    return CheckResult("imports", "ok", f"{len(_CORE_MODULES)} core modules import")


def check_adapters() -> CheckResult:
    from codetrials.adapters import registered_adapters

    adapters = registered_adapters()
    if "shell" in adapters:
        return CheckResult("adapters", "ok", ", ".join(adapters))
    return CheckResult("adapters", "fail", "built-in 'shell' adapter is not registered")


def check_schema_version() -> CheckResult:
    from codetrials.db.connection import SCHEMA_VERSION

    if SCHEMA_VERSION > 0:
        return CheckResult("schema", "ok", f"history schema v{SCHEMA_VERSION}")
    return CheckResult("schema", "fail", "invalid schema version")


def check_cli_commands() -> CheckResult:
    from codetrials.cli import app

    count = len(app.registered_commands) + len(app.registered_groups)
    if count > 0:
        return CheckResult("cli", "ok", f"{count} top-level commands/groups")
    return CheckResult("cli", "fail", "no CLI commands registered")


def check_packs_render() -> CheckResult:
    from codetrials.packs import pack_names, render_pack

    try:
        for name in pack_names():
            render_pack(name)
    except Exception as error:
        return CheckResult("packs", "fail", f"pack render failed: {error}")
    return CheckResult("packs", "ok", f"{len(pack_names())} security packs render")


def check_temp_writable() -> CheckResult:
    try:
        with tempfile.TemporaryDirectory() as directory:
            probe = Path(directory) / "probe.txt"
            probe.write_text("ok", encoding="utf-8")
    except OSError as error:
        return CheckResult("workspace", "fail", f"cannot write temp files: {error}")
    return CheckResult("workspace", "ok", "temp directory writable")


def check_optional_tools() -> CheckResult:
    from codetrials.security.tools import installed_tools, supported_tools

    installed = installed_tools()
    if installed:
        return CheckResult("security-tools", "ok", "available: " + ", ".join(installed))
    return CheckResult(
        "security-tools",
        "warn",
        f"no optional scanners installed (of {len(supported_tools())}); built-ins still run",
    )


ALL_CHECKS = (
    check_python_version,
    check_git_available,
    check_core_imports,
    check_adapters,
    check_schema_version,
    check_cli_commands,
    check_packs_render,
    check_temp_writable,
    check_optional_tools,
)
