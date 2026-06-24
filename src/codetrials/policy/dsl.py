"""A small, safe expression DSL for policy-as-code.

Rules look like::

    rules:
      - id: block-secrets
        when: finding.category == "secret_detected"
        decision: block

Expressions are parsed with ``ast`` and evaluated against a whitelist of node
types only — no function calls, no attribute traversal beyond the supplied
context, no ``eval``. Unsafe expressions are rejected at validation time.
"""

from __future__ import annotations

import ast
from dataclasses import dataclass
from typing import Literal, cast

Decision = Literal["block", "require_approval", "warn", "allow"]

_ALLOWED_NODES: tuple[type[ast.AST], ...] = (
    ast.Expression,
    ast.BoolOp,
    ast.And,
    ast.Or,
    ast.UnaryOp,
    ast.Not,
    ast.Compare,
    ast.Name,
    ast.Load,
    ast.Constant,
    ast.Attribute,
    ast.List,
    ast.Tuple,
    ast.Eq,
    ast.NotEq,
    ast.Lt,
    ast.LtE,
    ast.Gt,
    ast.GtE,
    ast.In,
    ast.NotIn,
)


_LITERAL_NAMES: dict[str, object] = {
    "true": True,
    "false": False,
    "null": None,
    "True": True,
    "False": False,
    "None": None,
}


class PolicyExpressionError(ValueError):
    """Raised when an expression is unsafe or malformed."""


@dataclass(frozen=True, slots=True)
class Rule:
    id: str
    when: str
    decision: Decision


@dataclass(frozen=True, slots=True)
class RuleMatch:
    rule_id: str
    decision: Decision


def compile_expression(expression: str) -> ast.Expression:
    """Parse and validate an expression, returning its AST.

    Raises ``PolicyExpressionError`` if it uses anything outside the whitelist.
    """
    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError as error:
        raise PolicyExpressionError(f"invalid expression {expression!r}: {error}") from error
    for node in ast.walk(tree):
        if not isinstance(node, _ALLOWED_NODES):
            raise PolicyExpressionError(
                f"disallowed syntax in {expression!r}: {type(node).__name__}"
            )
    return tree


def evaluate_expression(expression: str, context: dict[str, object]) -> bool:
    """Evaluate a validated expression against a context to a boolean."""
    tree = compile_expression(expression)
    return bool(_eval(tree.body, context))


def evaluate_rules(
    rules: tuple[Rule, ...], context: dict[str, object]
) -> tuple[RuleMatch, ...]:
    """Return the decisions of every rule whose condition matches."""
    matches: list[RuleMatch] = []
    for rule in rules:
        if evaluate_expression(rule.when, context):
            matches.append(RuleMatch(rule_id=rule.id, decision=rule.decision))
    return tuple(matches)


def resolve_decision(matches: tuple[RuleMatch, ...]) -> Decision:
    """Combine matched decisions, most-restrictive wins."""
    order: dict[Decision, int] = {"allow": 0, "warn": 1, "require_approval": 2, "block": 3}
    decision: Decision = "allow"
    for match in matches:
        if order[match.decision] > order[decision]:
            decision = match.decision
    return decision


def _eval(node: ast.AST, context: dict[str, object]) -> object:
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name):
        # YAML-style literals so rules can read naturally (true/false/null).
        if node.id in _LITERAL_NAMES:
            return _LITERAL_NAMES[node.id]
        if node.id in context:
            return context[node.id]
        raise PolicyExpressionError(f"unknown name in policy expression: {node.id}")
    if isinstance(node, ast.Attribute):
        base = _eval(node.value, context)
        return _attribute(base, node.attr)
    if isinstance(node, ast.BoolOp):
        values = [_eval(value, context) for value in node.values]
        if isinstance(node.op, ast.And):
            return all(values)
        return any(values)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
        return not _eval(node.operand, context)
    if isinstance(node, ast.List | ast.Tuple):
        return [_eval(element, context) for element in node.elts]
    if isinstance(node, ast.Compare):
        return _compare(node, context)
    raise PolicyExpressionError(f"unsupported expression node: {type(node).__name__}")


def _compare(node: ast.Compare, context: dict[str, object]) -> bool:
    left = _eval(node.left, context)
    for operator, comparator in zip(node.ops, node.comparators, strict=True):
        right = _eval(comparator, context)
        if not _apply_op(operator, left, right):
            return False
        left = right
    return True


def _apply_op(operator: ast.cmpop, left: object, right: object) -> bool:
    if isinstance(operator, ast.Eq):
        return left == right
    if isinstance(operator, ast.NotEq):
        return left != right
    if isinstance(operator, ast.In):
        return _contains(right, left)
    if isinstance(operator, ast.NotIn):
        return not _contains(right, left)
    return _ordered(operator, left, right)


def _ordered(operator: ast.cmpop, left: object, right: object) -> bool:
    if not isinstance(left, int | float) or not isinstance(right, int | float):
        raise PolicyExpressionError("ordered comparison requires numbers")
    if isinstance(operator, ast.Lt):
        return left < right
    if isinstance(operator, ast.LtE):
        return left <= right
    if isinstance(operator, ast.Gt):
        return left > right
    if isinstance(operator, ast.GtE):
        return left >= right
    raise PolicyExpressionError(f"unsupported comparison: {type(operator).__name__}")


def _contains(container: object, item: object) -> bool:
    if isinstance(container, list | tuple):
        return item in cast("list[object]", container)
    if isinstance(container, str):
        return isinstance(item, str) and item in container
    raise PolicyExpressionError("'in' requires a list, tuple, or string")


def _attribute(base: object, attribute: str) -> object:
    if isinstance(base, dict):
        return cast("dict[str, object]", base).get(attribute)
    raise PolicyExpressionError(
        f"attribute access is only allowed on context objects: .{attribute}"
    )
