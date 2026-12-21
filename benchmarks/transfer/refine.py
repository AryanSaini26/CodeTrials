"""Counterexample-guided refinement of frozen repairs on a known benchmark."""

import ast
import json
import sys
from itertools import chain, islice
from pathlib import Path

from audit import HERE, PIN, call, candidate, check, inputs, key, read_locked, sha
from holdout import passes
from search import proposals


def accumulators(source):
    """Try monotone updates for scalar assignments in loops."""
    lines = source.splitlines(keepends=True)
    for loop in ast.walk(ast.parse(source)):
        if not isinstance(loop, ast.For | ast.While):
            continue
        for node in ast.walk(loop):
            if not isinstance(node, ast.Assign) or len(node.targets) != 1:
                continue
            target = node.targets[0]
            value = node.value
            if not isinstance(target, ast.Name) or value.lineno != value.end_lineno:
                continue
            i = value.lineno - 1
            line = lines[i].encode()
            for reducer in ("min", "max"):
                expr = f"{reducer}({target.id}, {ast.unparse(value)})".encode()
                edit = (line[:value.col_offset] + expr + line[value.end_col_offset:]).decode()
                yield "".join([*lines[:i], edit, *lines[i + 1:]]), i + 1, edit.rstrip()


def refine(source, name, original, visible, calibration, budget=240):
    """Search using only public training rows and a separate calibration oracle."""
    if budget < 1:
        raise ValueError("budget must be positive")
    learned = []
    seen = set()
    tried = 0
    stream = chain([original], accumulators(source), proposals(source))
    for program, line, after in islice(stream, budget):
        digest = sha(program)
        if digest in seen:
            continue
        seen.add(digest)
        tried += 1
        if not passes(program, name, learned + visible):
            continue
        failure = next((row for row in calibration if not passes(program, name, [row])), None)
        if failure is None:
            return program, dict(
                tried=tried, learned=learned, selected=digest, line=line, after=after
            )
        learned.append(failure)
    return None, dict(tried=tried, learned=learned, selected=None)


def replay(root):
    lock = json.loads((HERE / "audit-lock.json").read_text())
    snapshot = (HERE / "holdout.json").read_text()
    if sha(snapshot) != lock["snapshot"] or lock["revision"] != PIN:
        raise ValueError("Unrecognized snapshot")
    reports = []
    for record in json.loads(snapshot):
        name = record["name"]
        if "digest" not in record:
            reports.append(dict(name=name, excluded=record["status"]))
            continue
        files = lock["files"]
        source = read_locked(root, files, f"python_programs/{name}.py")
        reference = read_locked(root, files, f"correct_python_programs/{name}.py")
        raw = read_locked(root, files, f"json_testcases/{name}.json")
        rows = [json.loads(line) for line in raw.splitlines() if line.strip()]
        rows = list({key(row): row for row in rows}.values())
        visible, withheld = rows[::2], rows[1::2]
        oracle = compile(reference, name, "exec")
        if check(oracle, name, rows)["failed"]:
            raise ValueError(f"Reference mismatch in {name}")
        public = {key(args) for args, _ in rows}
        extra = [args for args in inputs(name) if key(args) not in public]
        if len(set(map(key, extra))) != len(extra):
            raise ValueError(f"Duplicated probe in {name}")
        tune = [(args, call(oracle, name, args)) for args in extra[::2]]
        prior = candidate(source, record)
        original = prior, record["line"], record["after"]
        selected, report = refine(source, name, original, visible, tune)
        # Construct scoring labels only after the search returns a frozen selection.
        probes = [(args, call(oracle, name, args)) for args in extra[1::2]]
        report.update(name=name, original=sha(prior), calibration=len(tune),
                      withheld=len(withheld), probes=len(probes), probe_hash=sha(key(probes)))
        for label, program in (("before", prior), ("after_search", selected)):
            if program is not None:
                code = compile(program, name, "exec")
                report[label] = {
                    "public_failures": check(code, name, withheld)["failed"],
                    "probe_failures": check(code, name, probes)["failed"],
                }
        reports.append(report)
    return {"revision": PIN, "budget": 240, "programs": reports}


if __name__ == "__main__":
    print(json.dumps(replay(Path(sys.argv[1])), indent=2))
