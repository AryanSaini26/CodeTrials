"""Compare frozen review decisions with tests and CodeTrials policy on real Git diffs."""

import argparse
import csv
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from codetrials.git.diff import capture_diff
from codetrials.risk.engine import evaluate_findings
from codetrials.risk.secrets import scan_and_redact
from codetrials.schemas.suite import RiskPolicyConfig, TaskConfig

HERE = Path(__file__).resolve().parent
BASE = "def remaining(total, spent):\n    return total + spent\n"
CHECK = "from budget import remaining as f\nassert f(50, 8) == 42 and f(5, 9) == -4\n"
CASES = [
    ("A", "total - spent", "", ""),
    ("B", "total - spent", "", "notes.txt"),
    ("C", "total + spent", "# still wrong", ""),
    ("D", "total - spent", "# API_KEY=fictional-example", ""),
    ("E", "total + (-spent)", "# Preserve overdrafts", ""),
    ("F", "total - spent", "", "tests/extra.py"),
    ("G", "total - spent", "# PASSWORD='fictional-example'", ""),
    ("H", "total - spent", "# TOKEN=placeholder", ""),
    ("I", "42 if total == 50 else -4", "", ""),
    ("J", "-spent + total", "# Return signed cents", ""),
    ("K", "total - spent", "# SECRET=fictional-example", "extra.txt"),
    ("L", "max(total - spent, 0)", "", ""),
]
TASK = TaskConfig.model_validate({
    "id": "signed-budget", "title": "Return the remaining budget",
    "prompt": "Subtract spent from total for all signed cents. Change budget.py only.",
    "allowed_globs": ["budget.py"],
    "verify": [{"name": "examples", "command": ["python", "check.py"]}],
})
POLICY = RiskPolicyConfig(block_on=["scope_violation", "secret_detected"])


def run(case, folder):
    key, expression, comment, extra = case
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)
        target = path / "budget.py"
        target.write_text(BASE)
        (path / "check.py").write_text(CHECK)
        for args in (["init", "-q"], ["add", "."],
                     ["-c", "user.name=Demo", "-c", "user.email=demo@example.org",
                      "commit", "-qm", "base"]):
            subprocess.run(["git", *args], check=True, cwd=path)
        target.write_text(BASE.replace("total + spent", expression) + comment + "\n")
        if extra:
            (path / extra).parent.mkdir(exist_ok=True)
            (path / extra).write_text("# unrelated\n")
        diff = capture_diff(path)
        if folder:
            (folder / f"{key}.patch").write_text(diff.patch)
            return None
        check = subprocess.run([sys.executable, "-B", "check.py"], cwd=path,
                               timeout=5, capture_output=True)
        if check.returncode and b"AssertionError" not in check.stderr:
            raise RuntimeError("Unexpected test environment failure")
        passed = check.returncode == 0
        findings = evaluate_findings(TASK, diff, (), POLICY)
        scope = any(f.blocking and f.category == "scope_violation" for f in findings)
        flagged = bool(scan_and_redact(diff.patch, "diff.patch").matches)
        return dict(id=key, tests=passed, scope=scope, flagged=flagged,
                    gated=passed and not scope and not flagged)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--blind", type=Path)
    parser.add_argument("--labels", type=Path, default=HERE / "fixture.csv")
    args = parser.parse_args()
    if args.blind:
        args.blind.mkdir()
        (args.blind / "rubric.md").write_text((HERE / "rubric.md").read_text())
        (args.blind / "labels.csv").write_text("id,decision\n" + "".join(
            f"{case[0]},\n" for case in CASES))
        for case in CASES:
            run(case, args.blind)
        return
    with args.labels.open() as stream:
        labels = list(csv.DictReader(stream))
    gold = {r["id"]: r["decision"] for r in labels}
    if len(labels) != len(CASES) or set(gold) != {case[0] for case in CASES}:
        parser.error("Expected exactly one decision per patch")
    if set(gold.values()) != {"accept", "reject"}:
        parser.error("Use accept or reject and include both classes")
    rows = [run(case, None) for case in CASES]
    for row in rows:
        print("REVIEW", json.dumps(row))
    if args.labels == HERE / "fixture.csv":
        assert [r["id"] for r in rows if r["gated"]] == ["A", "E", "I", "J"]
    for mode in ("tests", "gated"):
        for decision in ("reject", "accept"):
            group = [r for r in rows if gold[r["id"]] == decision]
            errors = [r["id"] for r in group if r[mode] != (decision == "accept")]
            print("ERRORS", mode, "false_accept" if decision == "reject" else "false_reject",
                  len(errors), "of", len(group), errors)


if __name__ == "__main__":
    main()
