"""Rehearse fixes for known programs. Never use these answers for blind evaluation."""

import json
import math
import signal
import sys
from pathlib import Path
from types import GeneratorType

from audit import HERE, PIN, candidate, inputs, key, read_locked, sha
from holdout import same

# AI-assisted, task-specific corrections made after inspecting the examples.
# Keep these separate from search.py and the historical result files.
EDITS = {
    "bitcount": ("n ^=", "n &="),
    "find_in_sorted": ("binsearch(mid, end)", "binsearch(mid + 1, end)"),
    "flatten": ("yield flatten(x)", "yield x"),
    "is_valid_parenthesization": ("return True", "return depth == 0"),
    "kheapsort": ("for x in arr:", "for x in arr[k:]:"),
    "kth": ("kth(above, k)", "kth(above, k - num_lessoreq)"),
    "lis": ("longest = length + 1", "longest = max(longest, length + 1)"),
    "max_sublist_sum": ("= max_ending_here + x", "= max(0, max_ending_here + x)"),
    "mergesort": ("len(arr) == 0", "len(arr) <= 1"),
    "next_palindrome": ("(len(digit_list)) *", "(len(digit_list) - 1) *"),
    "possible_change": ("if total < 0:", "if total < 0 or not coins:"),
    "powerset": ("return [[first]", "return rest_subsets + [[first]"),
    "quicksort": ("x > pivot", "x >= pivot"),
    "shunting_yard": ("    while opstack:\n", "            opstack.append(token)\n\n"
                      "    while opstack:\n"),
    "sieve": ("any(n % p", "all(n % p"),
    "sqrt": ("abs(x - approx)", "abs(x - approx * approx)"),
    "subsequences": ("return []", "return [[]]"),
    "to_base": ("result + alphabet[i]", "alphabet[i] + result"),
}
REPLACEMENTS = {
    "knapsack": """
def knapsack(capacity, items):
    # Discard dominated states instead of allocating by the largest capacity.
    frontier = {0: 0}
    for weight, value in items:
        choices = dict(frontier)
        for w, v in frontier.items():
            new = w + weight
            if new <= capacity:
                choices[new] = max(choices.get(new, 0), v + value)
        frontier = {}
        best = -1
        for w, v in sorted(choices.items()):
            if v > best:
                best = frontier[w] = v
    return max(frontier.values())
""",
    "levenshtein": """
def levenshtein(source, target):
    costs = list(range(len(target) + 1))
    for i, a in enumerate(source, 1):
        row = [i]
        for j, b in enumerate(target, 1):
            row.append(min(costs[j] + 1, row[-1] + 1, costs[j-1] + (a != b)))
        costs = row
    return costs[-1]
""",
    "longest_common_subsequence": """
from functools import cache

@cache
def longest_common_subsequence(a, b):
    if not a or not b:
        return ""
    if a[0] == b[0]:
        return a[0] + longest_common_subsequence(a[1:], b[1:])
    return max(longest_common_subsequence(a, b[1:]),
               longest_common_subsequence(a[1:], b), key=len)
""",
    "wrap": """
def wrap(text, cols):
    lines = []
    while len(text) > cols:
        cut = text.rfind(" ", 1, cols + 1)
        cut = cols if cut < 1 else cut
        lines.append(text[:cut])
        text = text[cut:]
    return lines + ([text] if text else [])
""",
}


def edit(record, source):
    name = record["name"]
    if record["status"] == "pass":
        return candidate(source, record)
    if name in REPLACEMENTS:
        return REPLACEMENTS[name]
    before, after = EDITS[name]
    if source.count(before) != 1:
        raise ValueError(name)
    return source.replace(before, after)


def execute(code, name, args):
    signal.setitimer(signal.ITIMER_REAL, 2)
    try:
        scope = {"__name__": name}
        exec(code, scope)
        value = scope[name](*json.loads(key(args)))
        if isinstance(value, GeneratorType):
            value = list(value)
        return json.loads(json.dumps(value, allow_nan=False))
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)


def replay(root):
    lock = json.loads((HERE / "audit-lock.json").read_text())
    files = json.loads((HERE / "regression-lock.json").read_text())
    snapshot = (HERE / "holdout.json").read_text()
    if lock["revision"] != PIN or sha(snapshot) != lock["snapshot"]:
        raise ValueError("Wrong benchmark revision")
    results = []
    for record in json.loads(snapshot):
        name = record["name"]
        data = read_locked(root, lock["files"], f"json_testcases/{name}.json")
        source = read_locked(root, files, f"python_programs/{name}.py")
        patch = edit(record, source)
        code = compile(patch, name, "exec")
        cases = [json.loads(line) for line in data.splitlines() if line.strip()]
        cases = list({key(row): row for row in cases}.values())
        count = len(cases)
        if "digest" in record:
            ref = read_locked(root, lock["files"], f"correct_python_programs/{name}.py")
            oracle = compile(ref, name, "exec")
            seen = {key(args) for args, _ in cases}
            cases.extend((args, execute(oracle, name, args))
                         for args in inputs(name) if key(args) not in seen)
        if count != record["train"] + record["test"]:
            raise ValueError(name)
        failed = []
        tolerance = []
        for index, (args, expected) in enumerate(cases):
            actual = execute(code, name, args)
            if not same(actual, expected):
                failed.append(index)
                if name == "sqrt" and abs(actual - math.sqrt(args[0])) <= args[1]:
                    tolerance.append(index)
        results.append(dict(name=name, historical=record["status"], digest=sha(patch),
                            origin="frozen" if record["status"] == "pass" else "assisted",
                            examples=count, supplemental=len(cases) - count,
                            mismatches=failed, within_spec=tolerance))
    return results


if __name__ == "__main__":
    report = replay(Path(sys.argv[1]))
    print(json.dumps(report, indent=2))
    if any(row["mismatches"] != row["within_spec"] for row in report):
        raise SystemExit(1)
