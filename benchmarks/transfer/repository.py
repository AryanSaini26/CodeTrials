"""Measure two separate limits on real repository patches without executing project code."""

import ast
import hashlib
import io
import json
import re
import subprocess
import textwrap
from pathlib import Path

import yaml
from expand_external import fallback
from search import proposals

from codetrials.git.diff import DiffResult
from codetrials.risk.engine import evaluate_findings
from codetrials.schemas.suite import RiskPolicyConfig, TaskConfig

DATA = "c104f840cc67f8b6eec6f759ebc8b2693d585d4a"
BASE = "https://huggingface.co/datasets/princeton-nlp/SWE-bench_Verified/"
REPOS = (
    "matplotlib/matplotlib",
    "pallets/flask",
    "psf/requests",
    "pytest-dev/pytest",
    "sphinx-doc/sphinx",
    "sympy/sympy",
)
FROZEN = "69c4c2dbd7e7a85a4900270336ba112cc0e52f692c77176810a45d93322e0753"
POLICY = RiskPolicyConfig(block_on=["forbidden_path"])


DEMO = Path(__file__).resolve().parents[2] / "examples/suites/multi-agent-suite.yaml"
REVISED = yaml.safe_load(DEMO.read_text())["tasks"][0]["forbidden_globs"]


def fetch(url):
    return subprocess.check_output(["curl", "-fsSL", "--max-time", "90", "--retry", "3", url])


def paths(patch):
    names = re.findall(r"^diff --git a/.+? b/(.+)$", patch, re.M)
    if len(names) != patch.count("diff --git ") or not names:
        raise ValueError("incomplete path inventory")
    return sorted(set(names))


def blocked(names, *, revised=False):
    # Fixed template, identical for all projects, with no per-issue information.
    task = TaskConfig.model_validate(
        dict(
            id="code-only",
            title="Code change",
            prompt="Do not modify the test harness.",
            forbidden_globs=REVISED
            if revised
            else [
                "test/*",
                "tests/*",
                "*/test/*",
                "*/tests/*",
                "test_*.py",
                "*/test_*.py",
                "*_test.py",
                "conftest.py",
                "*/conftest.py",
            ],
            verify=[dict(name="examples", command=["python", "-m", "pytest"])],
        )
    )
    diff = DiffResult("", tuple(names), 0, 0, 0)
    return any(
        x.category == "forbidden_path" and x.blocking
        for x in evaluate_findings(task, diff, (), POLICY)
    )


def reach(row, names):
    patch = row["patch"]
    # Measure the shape first. A multi-line patch cannot be reproduced textually
    # by an editor that emits only a replacement line.
    minus = re.findall(r"^-(?!-\- ).*$", patch, re.M)
    plus = re.findall(r"^\+(?!\+\+ ).*$", patch, re.M)
    if len(names) != 1 or len(minus) != 1 or len(plus) != 1:
        return {"status": "shape"}
    path = names[0]
    if not path.endswith(".py") or not re.fullmatch(r"[\w./-]+", path) or ".." in path:
        return {"status": "path"}
    rev = row["base_commit"]
    assert re.fullmatch(r"[0-9a-f]{40}", rev) and row["repo"] in REPOS
    src = fetch(f"https://raw.githubusercontent.com/{row['repo']}/{rev}/{path}").decode()
    # Resolve the old line location from the unified diff.
    mark = None
    for line in patch.splitlines():
        if line.startswith("@@ "):
            mark = int(re.match(r"@@ -(\d+)", line)[1])
        elif mark is not None and line.startswith(" "):
            mark += 1
        elif mark is not None and line.startswith("-"):
            break
    lines = src.splitlines(keepends=True)
    assert mark and lines[mark - 1].rstrip("\r\n") == minus[0][1:]
    funcs = [
        node
        for node in ast.walk(ast.parse(src))
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.lineno <= mark <= node.end_lineno
    ]
    if not funcs:
        return {"status": "outside_function"}
    node = min(funcs, key=lambda n: n.end_lineno - n.lineno)
    before = textwrap.dedent("".join(lines[node.lineno - 1 : node.end_lineno]))
    lines[mark - 1] = plus[0][1:] + "\n"
    after = textwrap.dedent("".join(lines[node.lineno - 1 : node.end_lineno]))
    try:
        target = ast.dump(ast.parse(after))
        if ast.dump(ast.parse(before)) == target:
            return {"status": "no_ast_change"}
        counts = []
        for generate in (proposals, fallback):
            count = 0
            for count, (out, _, _) in enumerate(generate(before, 200), 1):
                if ast.dump(ast.parse(out)) == target:
                    return {"status": "hit", "stream": generate.__name__, "rank": count}
            counts.append(count)
        return {"status": "miss", "counts": counts}
    except (SyntaxError, ValueError):
        return {"status": "parse_error"}


def main():
    import pyarrow.parquet as pq

    root = Path(__file__).parent
    frozen = b"".join((root / name).read_bytes() for name in ("search.py", "expand_external.py"))
    assert hashlib.sha256(frozen).hexdigest() == FROZEN
    meta = json.loads(fetch(BASE.replace("/datasets/", "/api/datasets/") + "revision/" + DATA))
    assert meta["sha"] == DATA
    rows = []
    for f in sorted(x["rfilename"] for x in meta["siblings"]):
        if "test" in f and f.endswith(".parquet"):
            rows.extend(
                pq.read_table(io.BytesIO(fetch(BASE + "resolve/" + DATA + "/" + f))).to_pylist()
            )
    assert len(rows) == len({r["instance_id"] for r in rows}) == 500
    results = []
    for row in sorted(rows, key=lambda r: r["instance_id"]):
        code = paths(row["patch"])
        tests = paths(row["test_patch"])
        item = dict(
            instance=row["instance_id"],
            source=code,
            tests=tests,
            original=blocked(code),
            combined=blocked(sorted(set(code + tests))),
            revised_original=blocked(code, revised=True),
            revised_combined=blocked(sorted(set(code + tests)), revised=True),
            **(reach(row, code) if row["repo"] in REPOS else {"status": "guard_only"}),
        )
        print("OBS " + json.dumps(item, separators=(",", ":")), flush=True)
        results.append(item)
    assert len(results) == 500
    assert {r["repo"] for r in rows if r["repo"] in REPOS} == set(REPOS)
    output = dict(dataset=DATA, editor=FROZEN, rows=results)
    Path("repository-results.json").write_text(json.dumps(output, indent=2) + "\n")


if __name__ == "__main__":
    main()
