"""Stage a public Python repair benchmark. Run the execution phases in disposable Docker."""
import ast
import hashlib
import json
import os
import random
import signal
import sys
import warnings
from pathlib import Path

from search import proposals

LIMIT = 200
SHORTLIST = 6


def sha(data):
    return hashlib.sha256(data.encode()).hexdigest()


def timed_out(*_):
    raise TimeoutError


def passes(source, tests):
    if "def check(" not in tests or "\ncheck(" not in tests:
        return False
    random.seed(0)
    namespace = {"__name__": "__benchmark__"}
    signal.setitimer(signal.ITIMER_REAL, 0.18)
    try:
        exec(compile(source + "\n" + tests, "trial.py", "exec"), namespace)
        return True
    except (Exception, SystemExit):
        return False
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)


def assertions(code):
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return set()
    return {ast.dump(n.test) for n in ast.walk(tree) if isinstance(n, ast.Assert)}


def split(data, folder):
    tasks = [json.loads(line) for line in Path(data).read_text().splitlines() if line.strip()]
    assert len(tasks) == len({r["task_id"] for r in tasks}) == 164
    for name, fields in [
        ("problems", ["task_id", "prompt", "buggy_solution", "example_test"]),
        ("scoring", ["task_id", "prompt", "canonical_solution", "test"]),
    ]:
        path = Path(folder, name + ".json")
        path.write_text(json.dumps([{k: row[k] for k in fields} for row in tasks]))


def shortlist(problem):
    source = problem["prompt"] + problem["buggy_solution"]
    tests = problem["example_test"]
    meta = {"task_id": problem["task_id"], "tested": 0, "choices": []}
    if not tests.strip():
        return dict(meta, status="no_example")
    if not assertions(tests):
        return dict(meta, status="invalid_example")
    if passes(source, tests):
        return dict(meta, status="example_green")
    try:
        for code, line, _ in proposals(source, LIMIT):
            if line <= problem["prompt"].count("\n"):
                continue
            meta["tested"] += 1
            if passes(code, tests):
                meta["choices"].append(dict(sha=sha(code), line=line, code=code))
                if len(meta["choices"]) == SHORTLIST:
                    break
        if not meta["choices"] and os.getenv("EXPAND") == "yes":
            from expand_external import fallback
            meta["expanded"] = True
            for code, line, _ in fallback(source):
                if line <= problem["prompt"].count("\n"):
                    continue
                meta["tested"] += 1
                if passes(code, tests):
                    meta["choices"].append(dict(sha=sha(code), line=line, code=code))
                    if len(meta["choices"]) == SHORTLIST:
                        break
    except (SyntaxError, ValueError):
        return dict(meta, status="parse_error")
    return dict(meta, status="proposed" if meta["choices"] else "no_candidate")


def propose(tasks):
    for task in tasks:
        assert set(task) == {"task_id", "prompt", "buggy_solution", "example_test"}
        result = shortlist(task)
        print(json.dumps(result), flush=True)


def score(tasks, validation, predictions):
    assert len(tasks) == len(validation) == len(predictions) == 164
    for task, check, record in zip(tasks, validation, predictions, strict=True):
        assert task["task_id"] == check["task_id"] == record["task_id"]
        tests = check["test"]
        buggy = task["prompt"] + task["buggy_solution"]
        ref = check["prompt"] + check["canonical_solution"]
        a, b = assertions(task["example_test"]), assertions(tests)
        row = {k: record[k] for k in ("task_id", "tested", "status")}
        row.update(expanded=record.get("expanded", False),
                   extra_assertions=len(b - a), shared_assertions=len(a & b),
                   parent=passes(buggy, tests), reference=passes(ref, tests),
                   visible_reference=passes(ref, task["example_test"]))
        row["choices"] = []
        for item in record["choices"]:
            assert sha(item["code"]) == item["sha"]
            assert passes(item["code"], task["example_test"])
            verdict = passes(item["code"], tests)
            row["choices"].append(dict(sha=item["sha"], line=item["line"], green=verdict))
        for method in ["first", "model"]:
            index = record[method]
            row[method] = None if index is None else row["choices"][index]["sha"]
            row[method + "_pass"] = bool(
                index is not None and row["reference"] and not row["parent"]
                and row["visible_reference"] and row["choices"][index]["green"]
            )
        print(json.dumps(row), flush=True)


if __name__ == "__main__":
    warnings.simplefilter("ignore")
    signal.signal(signal.SIGALRM, timed_out)
    if sys.argv[1] == "split":
        split(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == "propose":
        propose(json.loads(Path(sys.argv[2]).read_text()))
    elif sys.argv[1] == "score":
        score(*(json.loads(Path(p).read_text()) for p in sys.argv[2:]))
    else:
        raise ValueError("Expected split, propose or score")
