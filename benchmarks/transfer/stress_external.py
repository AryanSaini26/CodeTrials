"""Differential audit of frozen selections with extra public inputs.

Use the original HumanEvalPack reference for comparisons. This is a separate
audit, not the official EvalPlus evaluator or a chance to reselect patches.
"""
import copy
import hashlib
import json
import math
import random
import signal
import sys
from pathlib import Path

from expand_external import fallback
from external import sha, timed_out
from search import proposals


def function(text, name):
    scope = {"__name__": "__audit__"}
    exec(compile(text, "task.py", "exec"), scope)
    return scope[name]


def call(fn, args):
    random.seed(0)
    signal.setitimer(signal.ITIMER_REAL, 8.0)
    signal.setitimer(signal.ITIMER_PROF, 2.0)
    try:
        return True, fn(*copy.deepcopy(args))
    except (Exception, SystemExit) as exc:
        return False, type(exc).__name__
    finally:
        signal.setitimer(signal.ITIMER_PROF, 0)
        signal.setitimer(signal.ITIMER_REAL, 0)


def equal(x, y, atol):
    if type(x) is not type(y):
        return False
    if type(x) is float:
        return math.isclose(x, y, rel_tol=1e-7, abs_tol=max(1e-7, atol))
    if isinstance(x, (tuple, list)):
        return len(x) == len(y) and all(equal(a, b, atol) for a, b in zip(x, y, strict=True))
    return x == y


def audit(row, task, check, plus):
    select = {row[k] for k in ("model", "first") if row[k + "_pass"]}
    if not select:
        return
    source = task["prompt"] + task["buggy_solution"]
    name = plus["entry_point"]
    expected = function(check["prompt"] + check["canonical_solution"], name)
    alternate = function(plus["prompt"] + plus["canonical_solution"], name)
    patches = {}
    stream = fallback(source) if row.get("expanded") else proposals(source, 200)
    for code, _, _ in stream:
        digest = sha(code)
        if digest in select:
            patches[digest] = function(code, name)
    assert set(patches) == select
    stats = {p: dict(mismatches=0, errors=0, timeouts=0) for p in patches}
    inputs = plus["plus_input"]
    controls = 0
    ref_timeouts = 0
    atol = plus["atol"]
    for i, args in enumerate(inputs):
        ok, answer = call(expected, args)
        other_ok, other = call(alternate, args)
        if not (ok and other_ok and equal(answer, other, atol)):
            controls += 1
            ref_timeouts += int((not ok and answer == "TimeoutError") or
                                (not other_ok and other == "TimeoutError"))
            continue
        for digest, fn in patches.items():
            valid, result = call(fn, args)
            if not valid or not equal(result, answer, atol):
                stat = stats[digest]
                stat.setdefault("first_bad_input", i)
                stat["mismatches"] += 1
                stat["errors"] += int(not valid)
                stat["timeouts"] += int(not valid and result == "TimeoutError")
    report = dict(task_id=row["task_id"], total=len(inputs), uncalibrated=controls,
                  compared=len(inputs)-controls, ref_timeouts=ref_timeouts, patches=stats)
    for k in ("first", "model"):
        if row[k + "_pass"]:
            mismatch = stats[row[k]]["mismatches"]
            report[k] = "failed" if mismatch else (
                "incomplete" if controls or not inputs else "passed"
            )
    return report


if __name__ == "__main__":
    signal.signal(signal.SIGALRM, timed_out)
    signal.signal(signal.SIGPROF, timed_out)
    records = json.loads(Path(sys.argv[4]).read_text())["rows"]
    examples, scoring = (json.loads(Path(p).read_text()) for p in sys.argv[1:3])
    raw = Path(sys.argv[3]).read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    print("INPUTS", digest, flush=True)
    assert digest == "42526ec0e7d5f3ee0b06d6ced98f8c8bae3d76519151bfb3d36f79010645bd7f"
    extra = {r["task_id"]: r for r in map(json.loads, raw.splitlines())}
    assert len(records) == len(extra) == 164
    for record, task, check in zip(records, examples, scoring, strict=True):
        assert record["task_id"] == task["task_id"] == check["task_id"]
        problem = extra[task["task_id"].replace("Python/", "HumanEval/")]
        result = audit(record, task, check, problem)
        if result:
            print("STRESS", json.dumps(result), flush=True)
