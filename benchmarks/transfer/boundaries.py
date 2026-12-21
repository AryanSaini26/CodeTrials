"""Offline boundary differential test. Only integer data enters the evaluator."""
import argparse
import ast
import hashlib
import json
import operator
from importlib.metadata import distribution
from pathlib import Path

ROOT = Path(__file__).parent
PROJECTS = ("numpy", "pandas", "matplotlib", "scipy", "pydantic", "pillow",
            "reportlab", "pypdf", "fonttools", "sympy")
OPS = {"Lt": operator.lt, "LtE": operator.le, "Gt": operator.gt, "GtE": operator.ge}
FLIP = {"Lt": "LtE", "LtE": "Lt", "Gt": "GtE", "GtE": "Gt"}
REVERSE = {"Lt": "Gt", "LtE": "GtE", "Gt": "Lt", "GtE": "LtE"}
SEED = "boundary-v1:15"


def sample(project):
    package = distribution(project)
    candidates = []
    for path in sorted(package.files or [], key=str):
        if path.suffix != ".py" or {"tests", "test", ".."} & set(path.parts):
            continue
        content = path.locate().read_bytes()
        digest = hashlib.sha256(content).hexdigest()
        try:
            tree = ast.parse(content)
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if not isinstance(node, ast.Compare) or len(node.ops) != 1:
                continue
            opname = type(node.ops[0]).__name__
            right = node.comparators[0]
            if opname not in OPS or not isinstance(node.left, ast.Name):
                continue
            if not isinstance(right, ast.Constant) or type(right.value) is not int:
                continue
            key = f"{project}:{path}:{node.lineno}:{node.col_offset}"
            candidates.append(dict(site=key, version=package.version, digest=digest,
                                   op=opname, limit=right.value))
    candidates.sort(key=lambda r: hashlib.sha256((SEED+r["site"]).encode()).digest())
    if len(candidates) < 15:
        raise ValueError(f"insufficient examples in {project}: {len(candidates)}")
    return candidates[:15]


def compare(record, inputs):
    op, bound = record["op"], record["limit"]
    if type(bound) is not int or op not in OPS:
        raise ValueError("Only ordered comparisons with integers are supported")
    expected = [OPS[op](x, bound) for x in inputs]
    mutant = [OPS[FLIP[op]](x, bound) for x in inputs]
    control = [OPS[REVERSE[op]](bound, x) for x in inputs]
    return {"mutant_caught": mutant != expected, "control_blocked": control != expected}


def report(rows):
    if len(set(r["site"] for r in rows)) != len(rows):
        raise ValueError("duplicate site")
    scores = {}
    for mode in ("fixed", "boundary"):
        caught = blocked = 0
        misses = []
        for row in rows:
            k = row["limit"]
            inputs = [-1, 0, 1] if mode == "fixed" else [k-1, k, k+1]
            outcome = compare(row, inputs)
            caught += outcome["mutant_caught"]
            blocked += outcome["control_blocked"]
            if not outcome["mutant_caught"]:
                misses.append(row["site"])
        scores[mode] = dict(mutants=len(rows), controls=len(rows), detected=caught,
                            rejected_controls=blocked, misses=misses)
    return scores


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--sample", action="store_true")
    args = parser.parse_args()
    if args.sample:
        data = [row for project in PROJECTS for row in sample(project)]
    else:
        data = report(json.loads((ROOT/"boundaries.json").read_text()))
    print(json.dumps(data, indent=2))
