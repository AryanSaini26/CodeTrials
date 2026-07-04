# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phases 26-28: verified playbook model, matching, and improvement loop."""

from __future__ import annotations

import pytest

from codetrials.workgraph.common import find_forbidden_keys
from codetrials.workgraph.playbook import (
    PlaybookError,
    build_feedback,
    compile_playbook,
    load_playbook,
    match_playbook,
    update_playbook,
    validate_playbook,
    verify_playbook,
)
from tests.workgraph_fixtures import artifacts, compiled


def test_compile_validate_verify_roundtrip() -> None:
    arts = artifacts("docs")
    playbook = compile_playbook(arts)
    assert playbook.status == "playbook_verified"
    assert validate_playbook(playbook) == []
    assert verify_playbook(playbook, source_workgraph=arts.workgraph)["verified"] is True
    assert load_playbook(playbook.to_yaml()).playbook_id == playbook.playbook_id
    assert find_forbidden_keys(playbook.to_dict()) == []


def test_sensitive_playbook_stricter() -> None:
    playbook = compile_playbook(artifacts("payment"))
    assert playbook.confidence_required == "high"
    assert playbook.human_approval_required_for_sensitive_domains is True


def test_match_and_feedback() -> None:
    arts = artifacts("docs")
    playbook = compile_playbook(arts)
    req, _ = compiled("docs")
    assert match_playbook(playbook, req).matched
    feedback = build_feedback(arts)
    updated = update_playbook(playbook, {**feedback, "node_failure_bucket": "high"})
    assert updated.confidence_required in {"high"}


def test_failed_source_rejected() -> None:
    from dataclasses import replace

    broken = replace(artifacts("feature"), graph_status="graph_failed")
    with pytest.raises(PlaybookError):
        compile_playbook(broken)
