"""Replay the exact reviewed Python module pairs. Use a disposable environment."""

import ast
import csv
import doctest
import subprocess
import sys
import time
from pathlib import Path

from codetrials.oracle.audit import audit


def read(revision: str, path: str) -> str:
    return subprocess.check_output(
        ["git", "-C", sys.argv[1], "show", f"{revision}:{path}"], text=True
    )


def case(name: str, example: doctest.Example) -> str:
    expression = ast.parse(example.source, mode="eval").body
    if not isinstance(expression, ast.Call) or ast.unparse(expression.func) != name:
        raise ValueError("Expected a direct call")
    expected = ast.literal_eval(example.want)
    return (
        f"from subject import {name}\ndef test_case():\n"
        f"    assert {ast.unparse(expression)} == {expected!r}\n"
    )


def main() -> None:
    fields = [
        "revision",
        "control_base",
        "new_base",
        "control_patch",
        "new_patch",
        "reproduced",
        "line",
        "operator",
        "control_mutant",
        "new_mutant",
        "detection",
        "warnings",
        "ms",
    ]
    writer = csv.DictWriter(sys.stdout, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    with Path(__file__).with_name("history.csv").open() as source:
        for row in csv.DictReader(source):
            rev, path, name = row["revision"], row["path"], row["function"]
            before, after = read(rev + "^", path), read(rev, path)
            fn = next(
                n
                for n in ast.parse(after).body
                if isinstance(n, ast.FunctionDef) and n.name == name
            )
            examples = doctest.DocTestParser().get_examples(ast.get_docstring(fn) or "")
            old, added = (case(name, examples[int(row[field])]) for field in ("control", "added"))
            if "--negative-control" in sys.argv[2:]:
                added = old
            start = time.monotonic()
            result = audit(before, after, old, added, function=name)
            writer.writerow(dict(result, revision=rev, ms=round((time.monotonic() - start) * 1000)))


if __name__ == "__main__":
    main()
