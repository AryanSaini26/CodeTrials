"""Frozen QuixBugs protocol. Stratify examples by index before candidate search."""
import copy
import hashlib
import json
import math
import signal
import sys
import types
from pathlib import Path

from search import proposals

ROOT = Path("/tasks")
SKIP = {"breadth_first_search", "depth_first_search", "detect_cycle", "minimum_spanning_tree",
        "reverse_linked_list", "shortest_path_length", "shortest_path_lengths",
        "shortest_paths", "topological_ordering"}
signal.signal(signal.SIGALRM, lambda *_: fail())


def fail():
    raise TimeoutError


def same(a, b):
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(same(i, j) for i, j in zip(a, b, strict=True))
    if type(a) in (float, int) and type(b) in (float, int):
        return math.isclose(a, b, abs_tol=1e-8, rel_tol=1e-8)
    return type(a) is type(b) and a == b


def passes(src, name, rows):
    for args, expected in rows:
        try:
            signal.setitimer(signal.ITIMER_REAL, 0.12)
            scope = {"__name__": name}
            exec(compile(src, name + ".py", "exec"), scope)
            inputs = args if isinstance(args, list) else [args]
            value = scope[name](*copy.deepcopy(inputs))
            if isinstance(value, types.GeneratorType):
                value = list(value)
            if not same(json.loads(json.dumps(value)), expected):
                return False
        except Exception:
            return False
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
    return True


def solve(src, name, train):
    for index, (candidate, n, line) in enumerate(proposals(src), 1):
        if passes(candidate, name, train):
            return candidate, index, n, line
    return None


def trial(path):
    name = path.stem
    rows = [json.loads(row) for row in path.read_text().splitlines() if row.strip()]
    src = (ROOT / "python_programs" / (name+".py")).read_text()
    ref = (ROOT / "correct_python_programs" / (name+".py")).read_text()
    rows = list({json.dumps(x, sort_keys=True): x for x in rows}.values())
    train, test = rows[::2], rows[1::2]
    out = dict(name=name, train=len(train), test=len(test))
    if not test or not passes(ref, name, rows):
        return dict(out, status="unsupported_reference")
    if passes(src, name, rows):
        return dict(out, status="parent_green")
    if passes(src, name, train):
        return dict(out, status="no_visible_failure")
    result = solve(src, name, train)
    if result is None:
        return dict(out, status="no_patch")
    candidate, rank, n, line = result
    success = passes(candidate, name, test)
    return dict(out, status="pass" if success else "overfit", rank=rank, line=n, after=line,
                digest=hashlib.sha256(candidate.encode()).hexdigest())


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
    for path in sorted((ROOT / "json_testcases").glob("*.json")):
        if path.stem in SKIP:
            continue
        try:
            result = trial(path)
        except Exception as e:
            result = dict(name=path.stem, status="unsupported_input", reason=type(e).__name__)
        print("OUT", json.dumps(result), flush=True)
