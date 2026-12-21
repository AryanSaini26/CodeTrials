"""Summarize test and automation paths in a commit range without running the target."""

import argparse
import json
import subprocess
from pathlib import Path

TESTS = [
    "test/*", "tests/*", "testing/*", "*/test/*", "*/tests/*", "*/testing/*",
    "test_*.py", "*/test_*.py", "*_test.py", "*_test.go", "conftest.py", "*/conftest.py",
    "*.test.ts", "*.test.tsx", "*.spec.ts", "*.test.js", "*.spec.js", ".github/workflows/*",
]


def git(root, *args):
    return subprocess.check_output(["git", *args], cwd=root, timeout=60)


def resolve(root, ref):
    raw = git(root, "rev-parse", "--verify", "--end-of-options", ref + "^{commit}")
    return raw.decode().strip()


def inventory(root, base, head):
    raw = git(root, "diff", "--no-renames", "--no-ext-diff", "--name-only", "-z", base, head, "--")
    return sorted(p.decode(errors="surrogateescape") for p in raw.split(b"\0") if p)


def review(paths):
    from codetrials.git.diff import DiffResult
    from codetrials.risk.engine import evaluate_findings
    from codetrials.schemas.suite import RiskPolicyConfig, TaskConfig

    task = TaskConfig.model_validate({
        "id": "change-scope", "title": "Path review",
        "prompt": "Report changes to tests and workflows.",
        "forbidden_globs": TESTS,
        "verify": [{"name": "examples", "command": ["python", "-m", "pytest"]}],
    })
    diff = DiffResult("", tuple(paths), 0, 0, 0)
    findings = evaluate_findings(task, diff, (), RiskPolicyConfig(block_on=["forbidden_path"]))
    return sorted(f.file_path for f in findings if f.category == "forbidden_path" and f.file_path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base")
    parser.add_argument("head", nargs="?", default="HEAD")
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--names", action="store_true", help="Include matched paths in local JSON")
    parser.add_argument("--strict", action="store_true", help="Exit 1 if a protected path changed")
    args = parser.parse_args()
    base, head = (resolve(args.repo, ref) for ref in (args.base, args.head))
    paths = inventory(args.repo, base, head)
    matches = review(paths)
    result = dict(base=base, head=head, changed=len(paths), protected=len(matches))
    if args.names:
        result["paths"] = matches
    print(json.dumps(result, sort_keys=True))
    return int(args.strict and bool(matches))


if __name__ == "__main__":
    raise SystemExit(main())
