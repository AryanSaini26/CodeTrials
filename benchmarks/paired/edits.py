"""Build a bounded one-line repair space from syntax, without a target file or test."""
import ast
import re
from typing import NamedTuple


class Edit(NamedTuple):
    line: int
    before: str
    after: str
    family: str
    score: int


def terms(text):
    return set(re.findall(r"[a-z_][a-z_0-9]*", text.lower()))


def mutations(node, line):
    """Yield local expression replacements in byte coordinates, as used by ast."""
    if isinstance(node, (ast.If, ast.IfExp, ast.While)):
        test = node.test
        if isinstance(test, ast.Name):
            yield test, f"{test.id} is not None", "presence"
            yield test, f"{test.id} is None", "absence"
        elif isinstance(test, ast.UnaryOp) and isinstance(test.op, ast.Not):
            if isinstance(test.operand, ast.Name):
                yield test, f"{test.operand.id} is None", "absence"
    if node.end_lineno != node.lineno:
        return
    if isinstance(node, ast.BoolOp) and isinstance(node.op, ast.Or) and len(node.values) == 2:
        first, other = node.values
        if isinstance(first, ast.Name):
            fallback = line[other.col_offset:other.end_col_offset].decode()
            for condition, family in (("is not None", "presence"), ("is None", "absence")):
                yield node, f"({first.id} if {first.id} {condition} else ({fallback}))", family
    if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.FloorDiv, ast.Div)):
        left = ast.unparse(node.left)
        right = ast.unparse(node.right)
        yield node, f"round(({left}) / ({right}))", "rounding"
        yield node, f"int(({left}) / ({right}))", "truncate"
    if isinstance(node, ast.Compare) and len(node.ops) == 1:
        flips = {ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt}
        alt = flips.get(type(node.ops[0]))
        if alt:
            yield node, ast.unparse(ast.Compare(node.left, [alt()], node.comparators)), "boundary"


def candidates(text, window, prompt, limit=6):
    """Select by issue vocabulary. Control and regression outcomes are never inputs."""
    visible = dict(window)
    words = terms(prompt)
    proposals = {}
    hints = {
        "presence": {"falsey", "falsy", "false", "supplied", "callable", "provided"},
        "absence": {"missing", "unset", "absent"},
        "rounding": {"round", "nearest", "rounding", "rounds"},
        "truncate": {"truncate", "discard"},
        "boundary": {"zero", "limit", "negative", "empty", "inclusive", "boundary"},
    }
    for node in ast.walk(ast.parse(text)):
        n = getattr(node, "lineno", None)
        if n not in visible:
            continue
        original = visible[n]
        raw = original.encode()
        for sub, replacement, family in mutations(node, raw):
            if sub.lineno != n or sub.end_lineno != n:
                continue
            new = raw[:sub.col_offset] + replacement.encode() + raw[sub.end_col_offset:]
            after = new.decode()
            if after == original or len(after) > 180:
                continue
            score = 6 * len(words & hints[family]) + len(words & terms(original))
            proposals[n, after] = Edit(n, original, after, family, score)
    return sorted(proposals.values(), key=lambda e: (-e.score, e.line, e.after))[:limit]


def apply(text, window, edit):
    """Apply a proposed change only to the exact visible original line."""
    if dict(window).get(edit.line) != edit.before or edit.before == edit.after:
        raise ValueError("Stale edit")
    if len(edit.after.splitlines()) != 1 or "\n" in edit.after or "\r" in edit.after:
        raise ValueError("Not a single line")
    lines = text.splitlines(keepends=True)
    raw = lines[edit.line - 1]
    before = raw.rstrip("\r\n")
    if before != edit.before:
        raise ValueError("Context mismatch")
    lines[edit.line - 1] = edit.after + raw[len(before):]
    new = "".join(lines)
    ast.parse(new)
    return new
