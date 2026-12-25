"""Attribute a regression assertion and one changed expression to individual tests."""

from __future__ import annotations

import argparse
import ast
import json
import sys
from difflib import SequenceMatcher
from pathlib import Path
from tempfile import TemporaryDirectory

from codetrials.runtime.runner import CommandRunner

_OPERATORS = {
    ">": ">=",
    ">=": ">",
    "<": "<=",
    "<=": "<",
    "==": "!=",
    "!=": "==",
    "+": "-",
    "-": "+",
    "True": "False",
    "False": "True",
}


def review(source: str) -> list[str]:
    """Flag review candidates, never infer intent from a pattern."""
    notes: list[str] = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Assert):
            test = node.test
            if (isinstance(test, ast.Constant) and test.value is True) or (
                isinstance(test, ast.Compare)
                and len(test.ops) == 1
                and isinstance(test.ops[0], ast.Eq)
                and isinstance(test.left, ast.Name)
                and ast.dump(test.left) == ast.dump(test.comparators[0])
            ):
                notes.append(f"Line {node.lineno} checks a constant or self-comparison")
        if isinstance(node, ast.ExceptHandler) and all(isinstance(n, ast.Pass) for n in node.body):
            notes.append(f"Line {node.lineno} ignores a caught exception")
        if isinstance(node, ast.Call):
            name = ast.unparse(node.func)
            if name.rsplit(".", 1)[-1] in {"patch", "mock", "Mock", "MagicMock"}:
                notes.append(f"Line {node.lineno} may replace the behavior under test")
            if name.endswith((".skip", ".skipif", ".xfail", ".skipTest")):
                notes.append(f"Line {node.lineno} may skip verification")
        if isinstance(node, ast.FunctionDef):
            for decorator in node.decorator_list:
                if ast.unparse(decorator).endswith((".skip", ".xfail")):
                    notes.append(f"Line {decorator.lineno} marks a test for skipping")
    return sorted(notes)


def _mutation(before: str, after: str, function: str | None) -> tuple[int, str, str] | None:
    """Restrict the replacement to a single AST operator, never text in a string."""
    lines = after.splitlines(keepends=True)
    delta = SequenceMatcher(None, before.splitlines(), after.splitlines(), autojunk=False)
    changed = {
        i + 1 for tag, _, _, a, b in delta.get_opcodes() if tag != "equal" for i in range(a, b)
    }
    choices = [
        n
        for fn in ast.walk(ast.parse(after))
        if isinstance(fn, ast.FunctionDef) and (function is None or fn.name == function)
        for n in ast.walk(fn)
        if isinstance(n, ast.expr) and n.lineno in changed and n.lineno == n.end_lineno
    ]
    for node in sorted(choices, key=lambda n: (n.lineno, n.col_offset)):
        line = lines[node.lineno - 1].encode()
        if isinstance(node, ast.BinOp):
            start, stop = node.left.end_col_offset, node.right.col_offset
        elif isinstance(node, ast.Compare) and len(node.ops) == 1:
            start, stop = node.left.end_col_offset, node.comparators[0].col_offset
        elif isinstance(node, ast.Constant) and isinstance(node.value, bool):
            start, stop = node.col_offset, node.end_col_offset
        else:
            continue
        if start is None or stop is None or node.end_col_offset is None:
            continue
        op = line[start:stop].strip().decode()
        if op not in _OPERATORS:
            continue
        # Record an executed expression rather than just a visited line.
        replacement = (
            line[node.col_offset : start]
            + _OPERATORS[op].encode()
            + line[stop : node.end_col_offset]
        )
        marked = b"__import__('builtins')._ct_record(" + replacement + b")"
        edited = lines.copy()
        edited[node.lineno - 1] = (
            line[: node.col_offset] + marked + line[node.end_col_offset :]
        ).decode()
        return node.lineno, f"{op} to {_OPERATORS[op]}", "".join(edited)
    return None


def _observe(source: str, case: str) -> tuple[str, bool]:
    with TemporaryDirectory() as temp:
        root = Path(temp)
        (root / "subject.py").write_text(source, encoding="utf-8")
        (root / "case.py").write_text(case, encoding="utf-8")
        script = Path(__file__).with_name("_test_process.py").resolve()
        outcome = CommandRunner().run(
            [sys.executable, "-I", "-B", str(script)], cwd=root, timeout_seconds=2
        )
        report = root / "observation.json"
        if outcome.succeeded and report.is_file():
            status, hit = json.loads(report.read_text(encoding="utf-8"))
            return str(status), bool(hit)
        return "inconclusive", False


def _repeat(source: str, case: str, *, mutant: bool = False) -> str:
    status, hit = _observe(source, case)
    if status == "inconclusive" or (status, hit) != _observe(source, case):
        return "inconclusive"
    return "uncovered" if mutant and not hit else status


def audit(
    before: str, after: str, control: str, added: str, *, function: str | None = None
) -> dict[str, object]:
    """Run each selected test against the same copies, twice per observation."""
    report: dict[str, object] = {"warnings": review(added), "detection": "inconclusive"}
    for stage, program in [("base", before), ("patch", after)]:
        report["control_" + stage] = _repeat(program, control)
        report["new_" + stage] = _repeat(program, added)
    report["reproduced"] = report["new_base"] == "fail" and report["new_patch"] == "pass"
    if report["new_patch"] != "pass" or report["control_patch"] != "pass":
        return report
    change = _mutation(before, after, function)
    if change is None:
        report["detection"] = "unsupported"
        return report
    line, operator, mutant = change
    old = _repeat(mutant, control, mutant=True)
    new = _repeat(mutant, added, mutant=True)
    report.update(line=line, operator=operator, control_mutant=old, new_mutant=new)
    if "inconclusive" not in (new, old):
        if new == "fail":
            report["detection"] = "shared" if old == "fail" else "new"
        elif old == "fail":
            report["detection"] = "control_only"
        else:
            report["detection"] = "uncovered" if old == new == "uncovered" else "survived"
    return report


def main(argv: list[str]) -> None:
    parser = argparse.ArgumentParser(description="Run trusted single-module regression checks.")
    for name in ("before", "after", "control", "added"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--function", help="Restrict to one changed Python function")
    args = parser.parse_args(argv)
    paths: list[Path] = [args.before, args.after, args.control, args.added]
    try:
        print(
            json.dumps(
                audit(*(p.read_text(encoding="utf-8") for p in paths), function=args.function),
                indent=2,
            )
        )
    except (OSError, SyntaxError, ValueError) as exc:
        parser.error(f"Check input files: {exc}")
