"""Re-evaluate frozen candidates without consulting evaluation outcomes during selection."""

import copy
import hashlib
import json
import signal
import sys
from itertools import combinations, combinations_with_replacement, permutations, product
from pathlib import Path

from holdout import same
from search import proposals

HERE = Path(__file__).parent
PIN = "4257f44b0ff1181dedaedee6a447e133219fcebf"


def key(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def inputs(name):
    """Generate bounded domains from the upstream docstrings, independent of the edits."""
    if name == "bucketsort":
        for n in range(6):
            for xs in product(range(3), repeat=n):
                yield [list(xs), 3]
    elif name in {"find_in_sorted", "find_first_in_sorted"}:
        # The plain search allows any correct index. Use distinct keys for exact scoring.
        select = combinations if name == "find_in_sorted" else combinations_with_replacement
        for n in range(5):
            for xs in select(range(-2, 3), n):
                for target in range(-3, 4):
                    yield [list(xs), target]
    elif name == "gcd":
        for a, b in product(range(25), repeat=2):
            if a or b:
                yield [a, b]
    elif name == "get_factors":
        for n in range(1, 129):
            yield [n]
    elif name == "hanoi":
        for n in range(7):
            for a, b in permutations(range(1, 4), 2):
                yield [n, a, b]
    elif name == "lcs_length":
        words = ["".join(xs) for n in range(5) for xs in product("ab", repeat=n)]
        for x, y in product(words, repeat=2):
            yield [x, y]
    elif name in {"lis", "next_permutation"}:
        for n in range(1, 7):
            for xs in permutations(range(-2, n - 2)):
                if name == "lis" or list(xs) != sorted(xs, reverse=True):
                    yield [list(xs)]
    elif name == "pascal":
        for n in range(1, 26):
            yield [n]
    elif name == "rpn_eval":
        for a, b, c in product((-3.0, -1.0, 1.0, 2.0), repeat=3):
            for left, right in product("+-*/", repeat=2):
                yield [[a, b, left, c, right]]
    else:
        raise ValueError(f"No specification for {name}")


def read_locked(root, lock, path):
    text = (root / path).read_text(encoding="utf8")
    if sha(text) != lock[path]:
        raise ValueError(f"Upstream content mismatch: {path}")
    return text


def candidate(source, record):
    for rank, (code, line, after) in enumerate(proposals(source), 1):
        if rank == record["rank"]:
            if (line, after, sha(code)) != (record["line"], record["after"], record["digest"]):
                raise ValueError(f"Candidate changed: {record['name']}")
            return code
    raise ValueError("Candidate rank missing")


def call(program, name, args):
    signal.setitimer(signal.ITIMER_REAL, 0.12)
    try:
        scope = {"__name__": name}
        exec(program, scope)
        return json.loads(json.dumps(scope[name](*copy.deepcopy(args)), allow_nan=False))
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)


def check(program, name, cases):
    failed = 0
    first = None
    for args, expected in cases:
        try:
            actual = call(program, name, args)
            if same(actual, expected):
                continue
        except (TimeoutError, MemoryError):
            raise
        except Exception as error:
            actual = {"exception": type(error).__name__}
        failed += 1
        if first is None:
            first = {"args": args, "expected": expected, "actual": actual}
    return {"count": len(cases), "failed": failed, "first": first}


def rescore(root, lock, record):
    name = record["name"]
    result = {"name": name, "original": record["status"]}
    data = read_locked(root, lock, f"json_testcases/{name}.json")
    rows = [json.loads(line) for line in data.splitlines() if line.strip()]
    rows = list({key(row): row for row in rows}.values())
    train, test = rows[::2], rows[1::2]
    if (len(train), len(test)) != (record["train"], record["test"]):
        raise ValueError(f"Split changed: {name}")
    if "digest" not in record:
        return result
    source = read_locked(root, lock, f"python_programs/{name}.py")
    frozen = candidate(source, record)
    program = compile(frozen, name, "exec")
    result["digest"] = sha(frozen)
    result["visible"] = check(program, name, train)
    result["held_out"] = check(program, name, test)
    if result["visible"]["failed"] or (
        (result["held_out"]["failed"] == 0) != (record["status"] == "pass")
    ):
        raise ValueError(f"Original result changed: {name}")

    seen = {key(args) for args, _ in rows}
    generated = [args for args in inputs(name) if key(args) not in seen]
    if not generated or len({key(args) for args in generated}) != len(generated):
        raise ValueError(f"Invalid supplemental domain: {name}")
    reference = read_locked(root, lock, f"correct_python_programs/{name}.py")
    oracle = compile(reference, name, "exec")
    # A failed oracle invalidates the run instead of counting as a failed candidate.
    if check(oracle, name, rows)["failed"]:
        raise ValueError(f"Reference failed public examples: {name}")
    fresh = [(args, call(oracle, name, args)) for args in generated]
    result["supplemental"] = check(program, name, fresh)
    result["supplemental"]["inputs_sha256"] = sha(key(generated))
    return result


def main(root):
    lock = json.loads((HERE / "audit-lock.json").read_text())
    snapshot = (HERE / "holdout.json").read_text()
    if lock["snapshot"] != sha(snapshot) or lock["revision"] != PIN:
        raise ValueError("Expected the original QuixBugs experiment")
    records = json.loads(snapshot)
    rows = [rescore(root, lock["files"], item) for item in records]
    print(json.dumps({"revision": PIN, "programs": rows}, indent=2))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
