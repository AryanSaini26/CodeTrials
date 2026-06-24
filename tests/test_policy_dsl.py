from __future__ import annotations

import json
from pathlib import Path
from typing import cast

import pytest

from codetrials.policy import (
    Decision,
    PolicyExpressionError,
    Rule,
    evaluate_expression,
    evaluate_rules,
    load_rules,
    resolve_decision,
    run_rule_fixture,
    validate_rules,
)


def _ctx() -> dict[str, object]:
    return {
        "finding": {"category": "secret_detected"},
        "file": {"category": "auth"},
        "agent": {"trust_score": 70},
        "verification": {"public_pass": True, "hidden_pass": False},
    }


def test_equality_and_attribute_access() -> None:
    assert evaluate_expression('finding.category == "secret_detected"', _ctx())
    assert not evaluate_expression('finding.category == "other"', _ctx())


def test_numeric_comparison() -> None:
    assert evaluate_expression("agent.trust_score < 90", _ctx())
    assert not evaluate_expression("agent.trust_score > 90", _ctx())


def test_boolean_and_in() -> None:
    assert evaluate_expression(
        'file.category in ["auth", "payment"] and agent.trust_score < 90', _ctx()
    )
    assert evaluate_expression(
        "verification.public_pass == true and verification.hidden_pass == false", _ctx()
    )


def test_rejects_function_calls() -> None:
    with pytest.raises(PolicyExpressionError):
        evaluate_expression('__import__("os").system("ls")', _ctx())


def test_rejects_unknown_name() -> None:
    with pytest.raises(PolicyExpressionError):
        evaluate_expression("mystery == 1", _ctx())


def test_rejects_arbitrary_attribute_traversal() -> None:
    # Attribute access only works on context dicts, not arbitrary objects.
    with pytest.raises(PolicyExpressionError):
        evaluate_expression('finding.category.__class__ == "x"', _ctx())


def test_evaluate_rules_and_resolve_decision() -> None:
    rules = (
        Rule("block-secrets", 'finding.category == "secret_detected"', "block"),
        Rule(
            "review-auth",
            'file.category == "auth" and agent.trust_score < 90',
            "require_approval",
        ),
        Rule("never", "agent.trust_score > 999", "warn"),
    )
    matches = evaluate_rules(rules, _ctx())
    ids = {m.rule_id for m in matches}
    assert ids == {"block-secrets", "review-auth"}
    assert resolve_decision(matches) == "block"  # most restrictive wins


def test_validate_rejects_bad_rules() -> None:
    rules = (
        Rule("", "x == 1", "block"),  # missing id, unknown name caught too
        Rule("dup", "agent.trust_score < 1", "block"),
        Rule("dup", "agent.trust_score < 1", cast("Decision", "nonsense")),
    )
    problems = validate_rules(rules)
    assert any("missing id" in p for p in problems)
    assert any("duplicate id" in p for p in problems)
    assert any("invalid decision" in p for p in problems)


def test_load_and_test_with_fixture(tmp_path: Path) -> None:
    policy = tmp_path / "policy.yaml"
    policy.write_text(
        "rules:\n"
        "  - id: block-secrets\n"
        '    when: finding.category == "secret_detected"\n'
        "    decision: block\n",
        encoding="utf-8",
    )
    fixture = tmp_path / "fixture.json"
    fixture.write_text(json.dumps(_ctx()), encoding="utf-8")
    rules = load_rules(policy)
    assert validate_rules(rules) == ()
    result = run_rule_fixture(rules, fixture)
    assert result.decision == "block"
