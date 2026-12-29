"""Check the packaged plan and run actual local histories with ordinary Git."""

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

from codetrials.pair.cli import main
from codetrials.pair.plan import Plan, Sample, differences, equal, load, observe
from codetrials.rollback.protocol import Object, pack

ROOT = Path(__file__).parents[1]
EXAMPLE = ROOT / "examples/pair"
OBSERVE = """
import json
from pathlib import Path

first = Path('writer').read_text() == 'fixed'
second = Path('reader').read_text() == 'fixed'
print('CODETRIALS ' + json.dumps({
    'id':'demo','inputs':{'weight':3.5},
    'steps':[{'operation':'stored','value':3.5 if first else 0.5},
             {'operation':'decoded','value':(3.5 if first else 0.5) if second else 'error'}],
}))
"""


def git(folder: Path, *args: str) -> str:
    return subprocess.check_output(
        ["git", "-c", "user.name=test", "-c", "user.email=test@example.org", *args],
        cwd=folder,
        text=True,
    ).strip()


def setup(tmp: Path, conflict: bool = False) -> Object:
    source = tmp / "tree"
    source.mkdir()
    git(source, "init", "-q", "-b", "main")
    for name in ["writer", "reader"]:
        (source / name).write_text("bad")
    git(source, "add", ".")
    git(source, "commit", "-qm", "base")
    git(source, "switch", "-qc", "a")
    (source / "writer").write_text("fixed")
    git(source, "commit", "-qam", "first")
    git(source, "switch", "-qc", "b", "main")
    (source / "reader").write_text("fixed")
    if conflict:
        (source / "writer").write_text("different")
    git(source, "commit", "-qam", "second")
    (source / "reader").write_text("uncommitted")
    probe = tmp / "probe.py"
    probe.write_text(OBSERVE)
    return {
        "version": "codetrials.pair.v1",
        "base": git(source, "rev-parse", "main"),
        "a": git(source, "rev-parse", "a"),
        "b": git(source, "rev-parse", "b"),
        "files": [
            {
                "file": probe.name,
                "target": "check.py",
                "sha256": hashlib.sha256(probe.read_bytes()).hexdigest(),
            }
        ],
        "build": None,
        "run": [sys.executable, "check.py"],
        "tolerance": 1e-12,
        "repeats": 2,
        "cases": [
            {
                "id": "demo",
                "inputs": {"weight": 3.5},
                "steps": [
                    {"operation": "stored", "value": 3.5},
                    {"operation": "decoded", "value": 3.5},
                ],
            }
        ],
    }


def execute(tmp: Path, plan: Object, code: int = 0) -> Object:
    path = tmp / "plan.json"
    path.write_bytes(pack(plan))
    out = tmp / "result"
    args = [str(path), "--repo", str(tmp / "tree"), "--out", str(out), "--trust-local-code"]
    if code:
        with pytest.raises(SystemExit) as exit_info:
            main(args)
        assert exit_info.value.code == code
    else:
        main(args)
    results: Object = json.loads((out / "report.json").read_text())
    return results


def test_two_partial_fixes(tmp_path: Path) -> None:
    plan = setup(tmp_path)
    results = execute(tmp_path, plan)
    r = results["revisions"]
    assert r["base"]["differences"] == {"demo": ["stored", "decoded"]}
    assert r["a"]["differences"] == {"demo": ["decoded"]}
    assert r["b"]["differences"] == {"demo": ["stored", "decoded"]}
    assert r["both"]["correct"] == 1 and len(r["both"]["attempts"]) == 2
    assert len({r[key]["tree"] for key in r}) == 4
    assert results["plan"] == plan
    note = (tmp_path / "result/review.md").read_text()
    assert "Only the combined tree" in note and "at `decoded`" in note
    source = tmp_path / "tree"
    assert git(source, "branch", "--show-current") == "b"
    assert (source / "reader").read_text() == "uncommitted"
    assert not (source / "check.py").exists()
    with pytest.raises(SystemExit):
        main(
            [
                str(tmp_path / "plan.json"),
                "--repo",
                str(source),
                "--out",
                str(tmp_path / "result"),
                "--trust-local-code",
            ]
        )
    assert (tmp_path / "result/review.md").read_text() == note


def test_conflict_retains_three_results(tmp_path: Path) -> None:
    r = execute(tmp_path, setup(tmp_path, True), 2)["revisions"]
    assert r["b"]["status"] == "mismatch"
    assert r["both"]["status"] == "conflict"
    assert r["both"]["tree"] is None and r["both"]["correct"] is None


def test_combination_still_fails(tmp_path: Path) -> None:
    plan = setup(tmp_path)
    plan["cases"][0]["steps"][0]["value"] = 9
    assert execute(tmp_path, plan, 1)["revisions"]["both"]["status"] == "mismatch"


@pytest.mark.parametrize(
    ("command", "script", "status"),
    [
        ("build", "raise SystemExit(45)", "build_failed"),
        ("run", "print('nothing')", "incomplete"),
        ("run", "print('CODETRIALS {')", "incomplete"),
        ("run", "raise SystemExit(1)", "incomplete"),
    ],
)
def test_unproven(tmp_path: Path, command: str, script: str, status: str) -> None:
    plan = setup(tmp_path)
    plan[command] = [sys.executable, "-c", script]
    r = execute(tmp_path, plan, 2)["revisions"]
    assert all(row["status"] == status and row["correct"] is None for row in r.values())


def test_repeats_disagree(tmp_path: Path) -> None:
    plan = setup(tmp_path)
    plan["run"] = [sys.executable, "-c", OBSERVE + "\nPath('writer').write_text('changed')"]
    r = execute(tmp_path, plan, 2)["revisions"]
    assert r["base"]["status"] == "mismatch"
    assert r["both"]["status"] == "incomplete"
    assert len(r["both"]["attempts"]) == 2


def test_review_required(tmp_path: Path) -> None:
    plan = setup(tmp_path)
    path = tmp_path / "plan.json"
    path.write_bytes(pack(plan))
    args = [str(path), "--repo", str(tmp_path / "tree"), "--out", str(tmp_path / "out")]
    with pytest.raises(SystemExit):
        main(args)
    assert not (tmp_path / "out").exists()
    plan["files"][0]["target"] = "../outside"
    path.write_bytes(pack(plan))
    with pytest.raises(ValueError, match="distinct relative"):
        load(path)
    plan["files"][0]["target"] = "ok"
    path.write_bytes(pack(plan))
    (tmp_path / "probe.py").write_text("changed")
    with pytest.raises(ValueError, match="SHA-256"):
        load(path)


def test_evidence_validation(tmp_path: Path) -> None:
    raw = setup(tmp_path)
    plan = Plan.model_validate(raw)
    case = raw["cases"][0]
    line = b"CODETRIALS " + pack(case) + b"\n"
    assert observe(plan, line) == plan.cases
    with pytest.raises(ValueError):
        observe(plan, line * 2)
    case["inputs"]["weight"] = 4
    with pytest.raises(ValueError):
        observe(plan, b"CODETRIALS " + pack(case))
    case["inputs"]["weight"] = 3.5
    case["steps"].reverse()
    with pytest.raises(ValueError):
        observe(plan, b"CODETRIALS " + pack(case))
    assert not equal(False, 0, 0)
    assert not equal([0, 1], [0, True], 0)
    assert equal([1.0000000000001], [1], 1e-12)
    assert not equal(1.01, 1, 1e-12)


def test_measured_demo_matches_plan_and_export() -> None:
    plan, _ = load(EXAMPLE / "plan.json")
    script = (ROOT / "frontend/public/pair/data.js").read_text()
    demo: Object = json.loads(script.split("window.sketchReplay = ")[1].rstrip(";\n"))
    assert demo["test"] == (EXAMPLE / "weighted_test.go").read_text()
    assert demo["commits"] == [plan.base, plan.a, plan.b]
    counts = [0] * 4
    for case, row in zip(plan.cases, demo["rows"], strict=True):
        assert case.inputs == {"scale": row[0], "zero": row[1]}
        assert len(row) == 6
        for i, values in enumerate(row[2:]):
            copy = case.model_dump()
            for step, value in zip(copy["steps"], values, strict=True):
                step["value"] = value
            actual = Sample.model_validate(copy)
            counts[i] += not differences(case, actual, plan.tolerance)
    assert counts == [2, 6, 4, 12]
