"""Check frozen replacement patches on distinct larger inputs with independent oracles."""

import json
import random
import sys
from itertools import chain
from pathlib import Path

from audit import HERE, PIN, candidate, check, inputs, key, read_locked, sha
from refine import accumulators, proposals


def longest_increasing(xs):
    # Independent quadratic dynamic program. No patience-sorting state.
    best = []
    for i, value in enumerate(xs):
        best.append(1 + max((best[j] for j in range(i) if xs[j] < value), default=0))
    return max(best)


def generate(name, seed, excluded):
    rng = random.Random(seed)
    seen = set(excluded)
    cases = []
    for i in range(1000):
        n = rng.randint(8, 64)
        xs = rng.sample(range(-10000, 10000), n)
        if name == "find_in_sorted":
            xs.sort()
            if i % 2:
                target = rng.choice(xs)
            elif i % 8 == 0:
                target = xs[0] - 1
            elif i % 8 == 2:
                target = xs[-1] + 1
            else:
                gaps = [a + 1 for a, b in zip(xs, xs[1:], strict=False) if a + 1 < b]
                target = rng.choice(gaps)
            args = [xs, target]
            expected = xs.index(target) if target in xs else -1
        elif name == "lis":
            args = [xs]
            expected = longest_increasing(xs)
        else:
            raise ValueError(name)
        if key(args) in seen:
            raise ValueError("Scoring overlap")
        seen.add(key(args))
        cases.append((args, expected))
    return cases


def challenge(root):
    lock = json.loads((HERE / "audit-lock.json").read_text())
    snapshot = (HERE / "holdout.json").read_text()
    if sha(snapshot) != lock["snapshot"] or lock["revision"] != PIN:
        raise ValueError("Invalid fixtures")
    old = {r["name"]: r for r in json.loads(snapshot)}
    rows = json.loads((HERE / "refinement.json").read_text())["programs"]
    results = []
    for row in rows:
        if row.get("selected") == row.get("original"):
            continue
        name = row["name"]
        source = read_locked(root, lock["files"], f"python_programs/{name}.py")
        original = candidate(source, old[name])
        stream = chain(accumulators(source), proposals(source))
        replacement = next(code for code, _, _ in stream if sha(code) == row["selected"])
        data = read_locked(root, lock["files"], f"json_testcases/{name}.json")
        excluded = {key(json.loads(line)[0]) for line in data.splitlines() if line.strip()}
        excluded.update(map(key, inputs(name)))
        seed = 260121
        cases = generate(name, seed, excluded)
        results.append(dict(
            name=name, seed=seed, selected=sha(replacement), cases_sha256=sha(key(cases)),
            before=check(compile(original, name, "exec"), name, cases),
            refined=check(compile(replacement, name, "exec"), name, cases),
        ))
    if len(results) != 2:
        raise ValueError("Expected two replacements")
    return results


if __name__ == "__main__":
    print(json.dumps(challenge(Path(sys.argv[1])), indent=2))
