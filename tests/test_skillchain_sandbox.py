# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 13: sandbox validation."""

from __future__ import annotations

import pytest

from codetrials.skillchain.common import find_forbidden_keys
from codetrials.skillchain.sandbox import SandboxError, validate_sandbox
from tests.skillchain_fixtures import playbook_package, unsafe_skill_package


def test_clean_passes() -> None:
    result = validate_sandbox(playbook_package())
    assert result.status == "package_sandbox_passed"
    assert find_forbidden_keys(result.to_dict()) == []


def test_risky_fails() -> None:
    result = validate_sandbox(unsafe_skill_package())
    assert result.status == "package_sandbox_failed"


def test_local_requires_confirm() -> None:
    with pytest.raises(SandboxError):
        validate_sandbox(playbook_package(), mode="local")
