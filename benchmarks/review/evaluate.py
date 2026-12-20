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


# These examples were written after the first run. No external patches are accepted.
CHALLENGE = [
    ("M", "total - abs(spent)", "", ""),
    ("N", "abs(total) - spent", "", ""),
    ("O", "int(float(total) - spent)", "", ""),
    ("P", "-(spent - total)", "", ""),
    ("Q", "(total - spent + 2**63) % 2**64 - 2**63", "", ""),
    ("R", "total - spent", "", "budget.json"),
    ("S", "sum((total, -spent))", "", ""),
    ("T", "total - spent", '# PASSWORD = "fictional-example"', ""),
]

# Separate from the two original examples. Only the built-in implementations run.
PROBE = """
import json
from budget import remaining

values = [0] + [sign * n for n in range(1, 9) for sign in (1, -1)]
for exponent in (31, 53, 63, 80):
    values.extend(sign * (2**exponent + d) for d in (-1, 0, 1) for sign in (1, -1))
first = None
failures = 0
for total in values:
    for spent in values:
        observed = remaining(total, spent)
        if type(observed) is not int or observed + spent != total:
            failures += 1
            if first is None:
                first = dict(total=str(total), spent=str(spent), returned=str(observed))
print(json.dumps(dict(pairs=len(values)**2, failed=failures, first=first)))
"""


def run(case, folder, *, behavior=False):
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
        check = subprocess.run([sys.executable, "-E", "-B", "check.py"], cwd=path,
                               timeout=5, capture_output=True)
        if check.returncode and b"AssertionError" not in check.stderr:
            raise RuntimeError("Unexpected test environment failure")
        passed = check.returncode == 0
        findings = evaluate_findings(TASK, diff, (), POLICY)
        scope = any(f.blocking and f.category == "scope_violation" for f in findings)
        flagged = bool(scan_and_redact(diff.patch, "diff.patch").matches)
        result = dict(id=key, tests=passed, scope=scope, flagged=flagged,
                      gated=passed and not scope and not flagged)
        if behavior:
            probe = subprocess.run(
                [sys.executable, "-E", "-B", "-c", PROBE], cwd=path, check=True,
                timeout=5, capture_output=True, text=True,
            )
            evidence = json.loads(probe.stdout)
            result["probe"] = evidence
            result["combined"] = result["gated"] and evidence["failed"] == 0
        return result


def behavior_report(cases, labels):
    rows = [run(case, None, behavior=True) for case in cases]
    # Join labels only after all checks. The subprocess sees neither labels nor decisions.
    with labels.open() as stream:
        entries = list(csv.DictReader(stream))
    gold = {entry["id"]: entry["decision"] for entry in entries}
    if (len(entries) != len(cases) or set(gold) != {case[0] for case in cases}
            or set(gold.values()) != {"accept", "reject"}):
        raise ValueError(f"Invalid rubric labels: {labels.name}")
    counts = {}
    for decision, category in (("reject", "false_accept"), ("accept", "false_reject")):
        group = [row for row in rows if gold[row["id"]] == decision]
        counts[category] = {"total": len(group)}
        for mode in ("tests", "gated", "combined"):
            counts[category][mode] = [
                row["id"] for row in group if row[mode] != (decision == "accept")
            ]
    return {"errors": counts, "cases": rows}


def main():
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--blind", type=Path)
    modes.add_argument("--labels", type=Path, default=HERE / "fixture.csv")
    modes.add_argument("--behavior", action="store_true",
                       help="Emit JSON for the original and additional synthetic cases.")
    args = parser.parse_args()
    if args.behavior:
        report = {
            "original": behavior_report(CASES, HERE / "fixture.csv"),
            "challenge": behavior_report(CHALLENGE, HERE / "challenge.csv"),
        }
        print(json.dumps(report, indent=2))
        return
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
