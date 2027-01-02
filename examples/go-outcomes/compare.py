"""Compare a single Go run per side. Only named terminal events describe test outcomes."""

import ast
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from codetrials.junit_review import compare


def read(lines):
    statuses = {"pass": "passed", "fail": "failed", "skip": "skipped"}
    cases = {}
    opened = set()
    packages = set()
    for line in lines:
        event = json.loads(line)
        name, package, action = event.get("Test"), event.get("Package"), event["Action"]
        if not package:
            raise ValueError("Missing package")
        if not name:
            if action in statuses:
                if package in packages:
                    raise ValueError("Expected one run per package")
                packages.add(package)
            continue
        key = (package, name)
        if action == "run":
            if key in opened or key in cases:
                raise ValueError("Repeated test")
            opened.add(key)
        if action in statuses:
            if key not in opened:
                raise ValueError("Unexpected completion")
            opened.remove(key)
            cases[key] = statuses[action]
    if not cases or opened or any(pkg not in packages for pkg, _ in cases):
        raise ValueError("Missing test or package completion")
    return cases


def convert(results):
    return {
        "test_ids": {f"{pkg}#{name}" for pkg, name in results},
        **{
            status: {f"{p}#{n}" for (p, n), s in results.items() if s == status}
            for status in ("passed", "failed", "skipped")
        },
        "skipped_count": list(results.values()).count("skipped"),
    }


def fixture(b):
    def event(action, name=None):
        return json.dumps({"Package": "sample", "Action": action, "Test": name})

    return [
        event("start"),
        event("run", "TestControl"),
        event("pass", "TestControl"),
        event("run", "TestA"),
        event("skip" if b else "fail", "TestA"),
        event("run", "TestB"),
        event("pass" if b else "skip", "TestB"),
        event("pass" if b else "fail"),
    ]


if __name__ == "__main__":
    before, after = read(fixture(False)), read(fixture(True))
    for bad in [[], fixture(False)[:-1], fixture(True)[:4] + fixture(True)[5:], fixture(True) * 2]:
        try:
            read(bad)
        except ValueError:
            continue
        raise AssertionError("Incomplete or repeated input")
    if len(sys.argv) == 4:
        with Path(sys.argv[1]).open() as base, Path(sys.argv[2]).open() as head:
            real = read(base), read(head)
        assert real == (before, after)
        print("Go runner results match both offline fixtures.")
    delta = compare(before, after)
    print(delta.transitions)
    assert delta.lost_clean_passes == 0
    assert delta.baseline.skipped == delta.candidate.skipped == 1
    assert delta.added_tests == delta.removed_tests == 0
    new_skips = convert(after)["skipped"] - convert(before)["skipped"]
    assert new_skips == {"sample#TestA"}
    print("New skip:", new_skips)
    if len(sys.argv) > 1:
        # Load only the pinned pure diff function, without Athena's optional providers.
        source = Path(sys.argv[-1]).read_text()
        fn = next(
            node
            for node in ast.parse(source).body
            if isinstance(node, ast.FunctionDef) and node.name == "diff_junit_outcomes"
        )
        env = {"Any": Any}
        exec(compile(ast.Module(body=[fn], type_ignores=[]), "verify_fix.py", "exec"), env)
        issues = env["diff_junit_outcomes"](convert(before), convert(after))
        print("Existing diff issues:", issues)
        assert issues == []
