from __future__ import annotations

import json
from pathlib import Path

import pytest

from codetrials.context_firewall import (
    CONTEXT_CLASSES,
    SENSITIVE_ACTION_CLASSES,
    TRUST_LEVELS,
    ContextEdge,
    ContextNode,
    ContextProvenanceGraph,
    ContextUnit,
    content_hash,
    get_unit,
    is_context_class,
    is_sensitive_action,
    is_trust_level,
    load_latest_units,
    load_units,
    save_units,
)
from codetrials.context_firewall.model import ContextModelError


def _unit(cid: str = "ctx_1", trust: str = "untrusted_context",
          klass: str = "repo_docs") -> ContextUnit:
    return ContextUnit(
        context_id=cid, session_id="s1", source_type="repo_docs", trust_level=trust,
        context_class=klass, content_hash=content_hash("hello"),
        redacted_summary="Repository documentation.", created_at="2026-06-28T00:00:00+00:00",
        metadata={"language_category": "python"},
    )


def test_trust_levels_and_classes_present() -> None:
    assert "trusted_user_intent" in TRUST_LEVELS
    assert "poisoned_context" in TRUST_LEVELS
    assert "mcp_tool_description" in CONTEXT_CLASSES
    assert "read_secret" in SENSITIVE_ACTION_CLASSES


@pytest.mark.parametrize("level", TRUST_LEVELS)
def test_all_trust_levels_validate(level: str) -> None:
    assert is_trust_level(level)
    _unit(trust=level).validate()


@pytest.mark.parametrize("klass", CONTEXT_CLASSES)
def test_all_context_classes_validate(klass: str) -> None:
    assert is_context_class(klass)
    _unit(klass=klass).validate()


def test_sensitive_action_validation() -> None:
    assert is_sensitive_action("read_secret")
    assert not is_sensitive_action("eat_lunch")


def test_invalid_trust_level_rejected() -> None:
    with pytest.raises(ContextModelError):
        _unit(trust="totally_trusted").validate()


def test_invalid_context_class_rejected() -> None:
    with pytest.raises(ContextModelError):
        _unit(klass="mystery").validate()


def test_public_dict_excludes_raw_content() -> None:
    unit = _unit()
    public = unit.to_public_dict()
    # Hash is present; raw content is never stored.
    assert public["content_hash"] == content_hash("hello")
    assert "hello" not in json.dumps(public)
    assert "content" not in public


def test_content_hash_stable() -> None:
    assert content_hash("abc") == content_hash("abc")
    assert content_hash("abc") != content_hash("abd")


def test_graph_model() -> None:
    nodes = (ContextNode("n1", "context_unit", "docs"),
             ContextNode("n2", "runtime_action", "shell"))
    edges = (ContextEdge("n1", "n2", "influenced_action"),)
    graph = ContextProvenanceGraph("g1", "s1", nodes, edges)
    assert graph.node("n1") is not None
    assert graph.node("missing") is None
    assert len(graph.nodes) == 2


def test_save_and_load_units(tmp_path: Path) -> None:
    units = [_unit("ctx_a"), _unit("ctx_b", trust="poisoned_context")]
    save_units(tmp_path, "s1", units)
    loaded = load_units(tmp_path, "s1")
    assert len(loaded) == 2
    latest = load_latest_units(tmp_path)
    assert {u.context_id for u in latest} == {"ctx_a", "ctx_b"}
    found = get_unit(tmp_path, "ctx_b")
    assert found is not None
    assert found.trust_level == "poisoned_context"
    assert get_unit(tmp_path, "missing") is None
