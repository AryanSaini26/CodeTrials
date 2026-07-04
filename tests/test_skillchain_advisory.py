# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 20: advisories and revocation."""

from __future__ import annotations

from pathlib import Path

import pytest

from codetrials.skillchain.advisory import (
    AdvisoryError,
    active_advisory,
    create_advisory,
    is_revoked,
    revoke_version,
    save_advisory,
    save_revocation,
)
from codetrials.skillchain.common import find_forbidden_keys
from codetrials.skillchain.store import init_layout


def test_advisory_active(tmp_path: Path) -> None:
    init_layout(tmp_path)
    advisory = create_advisory(package="billing-limits", reason="unsafe-permission")
    save_advisory(tmp_path, advisory)
    assert active_advisory(tmp_path, "billing-limits") is not None
    assert find_forbidden_keys(advisory.to_dict()) == []


def test_revoke_requires_confirm() -> None:
    with pytest.raises(AdvisoryError):
        revoke_version(package="x", version="1.0.0", reason="secret", confirm=False)


def test_revocation_blocks(tmp_path: Path) -> None:
    init_layout(tmp_path)
    revocation = revoke_version(package="x", version="1.0.0", reason="secret", confirm=True)
    save_revocation(tmp_path, revocation)
    assert is_revoked(tmp_path, "x", "1.0.0")
