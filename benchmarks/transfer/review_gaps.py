"""Explain disagreements on twelve locked selections in a separate follow-up.

Only execute inside the networkless, resource-limited audit container.
No scores, source candidates, or original verdicts are rewritten.
"""

import hashlib
import itertools
import json
import math
import signal
from collections import Counter
from pathlib import Path

from expand_external import fallback
from external import sha, timed_out
from search import proposals
from stress_external import call, equal, function

HERE = Path(__file__).parent


def adjudicate(number, args):
    """Small explicit contracts. Abstain on ambiguous or out-of-domain inputs."""
    x = args[0]
    if number == 22:
        if any(isinstance(v, bool) for v in x):
            return "bool_as_int", None
        return "ok", [v for v in x if type(v) is int]
    if number == 39:
        # First ten Fibonacci primes, checked on the bounded test set.
        values = [2, 3, 5, 13, 89, 233, 1597, 28657, 514229, 433494437]
        if 1 <= x <= len(values):
            return "ok", values[x - 1]
        return "outside_reference_range", None
    if number == 44:
        base = args[1]
        if x < 0 or not 2 <= base < 10:
            return "outside_base_contract", None
        digits = []
        while x:
            x, rem = divmod(x, base)
            digits.append(str(rem))
        return "ok", "".join(reversed(digits)) or "0"
    if number == 49:
        p = args[1]
        if x < 0 or p <= 0:
            return "invalid_exponent_or_modulus", None
        return "ok", pow(2, x, p)
    if number == 55:
        if not 0 <= x <= 10000:
            return "outside_reference_range", None
        a, b = 0, 1
        for _ in range(x):
            a, b = b, a + b
        return "ok", a
    if number == 76:
        n = args[1]
        if x < 1 or n < 1:
            return "nonpositive_power_domain", None
        if n > 1:
            while x % n == 0:
                x //= n
        return "ok", x == 1
    if number == 95:
        # JSON key conversion cannot recover the original type of numeric keys.
        if any(isinstance(k, str) and k.isnumeric() for k in x):
            return "json_key_type", None
        return "ok", bool(x) and all(isinstance(k, str) for k in x) and (
            all(k.isupper() for k in x) or all(k.islower() for k in x)
        )
    if number == 111:
        if any(len(word) != 1 or not word.islower() for word in x.split()):
            return "outside_letter_contract", None
        counts = Counter(x.split())
        return "ok", {k: v for k, v in counts.items() if v == max(counts.values())}
    if number == 114:
        if not x:
            return "empty_array", None
        high = prefix = 0
        result = x[0]
        for n in x:
            prefix += n
            result = min(result, prefix - high)
            high = max(high, prefix)
        return "ok", result
    if number == 125:
        if any(c.isspace() for c in x):
            return "ok", x.split()
        if "," in x:
            if "" in x.split(","):
                return "empty_comma_field", None
            return "ok", x.split(",")
        return "ok", sum(c in "bdfhjlnprtvxz" for c in x)
    if number == 147:
        if x < 1:
            return "nonpositive_length", None
        counts = Counter((i * i - i + 1) % 3 for i in range(1, x + 1))
        return "ok", sum(math.comb(v, 3) for v in counts.values()) + (
            counts[0] * counts[1] * counts[2]
        )
    if number == 150:
        prime = x >= 2 and all(x % i for i in range(2, math.isqrt(x) + 1))
        return "ok", args[1 if prime else 2]
    raise ValueError(number)


def controls():
    return {
        22: [([a, b],) for a, b in itertools.product([0, -2, "2", None, 1.0, []], repeat=2)],
        39: [(i,) for i in range(1, 11)],
        44: [(x, b) for x in range(80) for b in range(2, 10)],
        49: [(n, p) for n in range(40) for p in range(1, 18)],
        55: [(x,) for x in range(26)],
        76: [(x, n) for x in range(1, 65) for n in range(1, 9)],
        95: [
            (dict.fromkeys(keys),)
            for keys in itertools.product(["A", "b", "CD", "aB", ""], repeat=2)
        ],
        111: [(" ".join(s),) for s in itertools.product(["a", "b", "c", ""], repeat=4)],
        114: [(list(s),) for s in itertools.product([-3, -1, 0, 1, 3], repeat=4)],
        125: [(s,) for s in ("a b", "a,b", "ABC", "abc", "a\tb", "", "a,b c")],
        147: [(i,) for i in range(1, 50)],
        150: [(i, "p", "q") for i in range(-2, 202)],
    }


def inspect(row, task, check, plus, control):
    n = int(row["task_id"].split("/")[1])
    name = plus["entry_point"]
    source = task["prompt"] + task["buggy_solution"]
    stream = fallback(source) if row.get("expanded") else proposals(source, 200)
    patch = function(next(c for c, _, _ in stream if sha(c) == row["model"]), name)
    refs = [function(r["prompt"] + r["canonical_solution"], name) for r in (check, plus)]
    status = Counter()
    samples = {}
    for group, inputs in (("extra", plus["plus_input"]), ("new", control)):
        for i, args in enumerate(inputs):
            left, right = [call(ref, args) for ref in refs]
            if group == "extra" and left[0] and right[0] and equal(left[1], right[1], plus["atol"]):
                status["already_agreed"] += 1
                continue
            reason, answer = adjudicate(n, args)
            if reason != "ok":
                verdict = "abstain_" + reason
            else:
                ok, result = call(patch, args)
                if ok:
                    verdict = "match" if equal(answer, result, plus["atol"]) else "mismatch"
                else:
                    verdict = "timeout" if result == "TimeoutError" else "error"
            status[group + "_" + verdict] += 1
            samples.setdefault(group + "_" + verdict, i)
    return dict(task=n, selected=row["model"], counts=dict(status), first_index=samples)


def main():
    signal.signal(signal.SIGALRM, timed_out)
    signal.signal(signal.SIGPROF, timed_out)
    rows = json.loads((HERE / "expanded-results.json").read_text())["rows"]
    prior = json.loads((HERE / "expanded-audit.json").read_text())["rows"]
    problems, scoring = (json.loads(Path(p).read_text()) for p in ["/examples.json", "/tests.json"])
    raw = Path("/plus.jsonl").read_bytes()
    expected = "42526ec0e7d5f3ee0b06d6ced98f8c8bae3d76519151bfb3d36f79010645bd7f"
    assert hashlib.sha256(raw).hexdigest() == expected
    extra = {r["task_id"]: r for r in map(json.loads, raw.splitlines())}
    control = controls()
    assert {r["task_id"] for r in prior if r.get("model") == "incomplete"} == {
        f"Python/{n}" for n in control
    }
    for n, cases in control.items():
        assert (
            rows[n]["task_id"] == problems[n]["task_id"] == scoring[n]["task_id"] == f"Python/{n}"
        )
        report = inspect(rows[n], problems[n], scoring[n], extra[f"HumanEval/{n}"], cases)
        print("GAP", json.dumps(report), flush=True)


if __name__ == "__main__":
    main()
