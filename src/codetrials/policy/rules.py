"""Load, validate, and test policy v2 rule files."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import cast

import yaml

from codetrials.policy.dsl import (
    Decision,
    PolicyExpressionError,
    Rule,
    RuleMatch,
    compile_expression,
    evaluate_rules,
    resolve_decision,
)

_VALID_DECISIONS = ("block", "require_approval", "warn", "allow")


@dataclass(frozen=True, slots=True)
class RuleTestResult:
    matches: tuple[RuleMatch, ...]
    decision: Decision


def load_rules(path: Path) -> tuple[Rule, ...]:
    """Load rules from a YAML file with a top-level ``rules:`` list."""
    document = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(document, dict):
        raise ValueError("policy file must be a mapping")
    raw_rules = cast("dict[str, object]", document).get("rules", [])
    if not isinstance(raw_rules, list):
        raise ValueError("'rules' must be a list")
    rules: list[Rule] = []
    for entry in cast("list[object]", raw_rules):
        if not isinstance(entry, dict):
            continue
        item = cast("dict[str, object]", entry)
        rules.append(
            Rule(
                id=str(item.get("id", "")),
                when=str(item.get("when", "")),
                decision=cast("Decision", str(item.get("decision", "warn"))),
            )
        )
    return tuple(rules)


def validate_rules(rules: tuple[Rule, ...]) -> tuple[str, ...]:
    """Return a list of problems; empty means the ruleset is valid."""
    problems: list[str] = []
    seen: set[str] = set()
    for index, rule in enumerate(rules):
        label = rule.id or f"rule[{index}]"
        if not rule.id:
            problems.append(f"{label}: missing id")
        elif rule.id in seen:
            problems.append(f"{label}: duplicate id")
        else:
            seen.add(rule.id)
        if rule.decision not in _VALID_DECISIONS:
            problems.append(f"{label}: invalid decision {rule.decision!r}")
        if not rule.when.strip():
            problems.append(f"{label}: empty 'when' expression")
            continue
        try:
            compile_expression(rule.when)
        except PolicyExpressionError as error:
            problems.append(f"{label}: {error}")
    return tuple(problems)


def run_rule_fixture(rules: tuple[Rule, ...], fixture_path: Path) -> RuleTestResult:
    """Evaluate rules against a JSON fixture context."""
    raw = json.loads(fixture_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("fixture must be a JSON object")
    context = cast("dict[str, object]", raw)
    matches = evaluate_rules(rules, context)
    return RuleTestResult(matches=matches, decision=resolve_decision(matches))
