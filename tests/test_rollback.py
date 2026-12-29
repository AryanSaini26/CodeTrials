"""Public command contract, including negative controls and privacy boundaries."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from codetrials.rollback.check import Case, compare
from codetrials.rollback.cli import main
from codetrials.rollback.protocol import parse

DEMO = Path(__file__).resolve().parents[1] / "examples/rollback"


def call(
    capture: pytest.CaptureFixture[str],
    expected: int,
    case: Path,
    left: Path,
    right: Path,
    *flags: str,
) -> dict[str, Any]:
    args = [str(case), "--old", str(left), "--new", str(right), "--json", *flags]
    if expected:
        with pytest.raises(SystemExit) as failure:
            main(args)
        assert failure.value.code == expected
    else:
        main(args)
    output = capture.readouterr()
    assert not output.err and "sensitive" not in output.out
    return json.loads(output.out)


def test_reduction_and_generated_test(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    dest = tmp_path / "witness"
    summary = tmp_path / "summary.md"
    original = DEMO / "priority.json"
    old, new = DEMO / "old_job.py", DEMO / "new_job.py"
    report = call(capsys, 1, original, old, new, "--export", str(dest), "--summary", str(summary))
    assert report["status"] == "failed"
    assert [r["status"] for r in report["routes"]] == ["passed"] * 5 + ["changed"]
    assert report["routes"][-1]["rules"] == ["priority"]
    assert "new → old → new | changed | restore | priority" in summary.read_text()
    assert "urgent" not in summary.read_text()
    assert "urgent" not in (dest / "evidence.json").read_text()
    assert json.loads((dest / "case.json").read_text())["input"] == {
        "ticket": 7,
        "priority": "urgent",
    }
    assert report["reduction"]["exhausted"]
    assert report["reduction"]["final_bytes"] < report["reduction"]["original_bytes"]
    assert (dest / ".gitignore").read_text().strip() == "*"
    args = [sys.executable, "-m", "pytest", "-q", str(dest / "test_rollback.py")]
    env = dict(os.environ, PYTEST_DISABLE_PLUGIN_AUTOLOAD="1", PYTEST_ADDOPTS="")
    assert subprocess.run(args, cwd=tmp_path, env=env, capture_output=True).returncode == 1
    env["CT_OLD"] = str(DEMO / "preserving_job.py")
    subprocess.run(args, cwd=tmp_path, env=env, capture_output=True, check=True)
    assert "already exists" in call(capsys, 2, original, old, new, "--export", str(dest))["error"]


def test_reader_is_strict(capsys: pytest.CaptureFixture[str]):
    report = call(capsys, 1, DEMO / "plan.json", DEMO / "plan_reader.py", DEMO / "proposed_plan.py")
    assert [r["status"] for r in report["routes"]] == [
        "passed",
        "passed",
        "passed",
        "excluded",
        "rejected",
        "excluded",
    ]


def test_restart_control_precedes_upgrade(capsys: pytest.CaptureFixture[str]):
    report = call(capsys, 2, DEMO / "ticket.json", DEMO / "ticket.py", DEMO / "broken_ticket.py")
    assert report["status"] == "inconclusive"
    assert len(report["routes"]) == 2
    assert report["routes"][-1]["rules"] == ["acknowledgements", "team"]


def test_declared_policy(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    case = tmp_path / "case.json"
    case.write_text(
        json.dumps({**json.loads((DEMO / "priority.json").read_bytes()), "rollback": "unsupported"})
    )
    result = call(capsys, 0, case, DEMO / "old_job.py", DEMO / "new_job.py")
    assert [r["status"] for r in result["routes"]] == ["passed"] * 4 + ["excluded", "excluded"]
    assert result["routes"][-1]["stage"] == "policy"


def test_filtered_environment_diagnostics_and_output(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
):
    worker = tmp_path / "sensitive.py"
    worker.write_text("""
import os,sys
assert "SENSITIVE" not in os.environ
print("sensitive",file=sys.stderr)
print("sensitive")
os.write(1,b"sensitive")
def prepare(seed):
    return seed
def observe(data):
    return {"ticket":data["ticket"],"priority":data["priority"],"extra":"sensitive"}
def retry(data):
    return data
""")
    monkeypatch.setenv("SENSITIVE", "sensitive")
    call(capsys, 0, DEMO / "priority.json", worker, worker)
    worker.write_text('raise RuntimeError("sensitive")')
    assert "setup" in call(capsys, 2, DEMO / "priority.json", worker, worker)["error"]
    worker.write_text("import time; time.sleep(10)")
    assert (
        "timeout"
        in call(capsys, 2, DEMO / "priority.json", worker, worker, "--timeout", "0.1")["error"]
    )


def test_bad_pins_and_invalid_input(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    pins = tmp_path / "bad.txt"
    pins.write_text("pydantic==0.0.1")
    reader = DEMO / "new_job.py"
    assert (
        "pin"
        in call(capsys, 2, DEMO / "priority.json", reader, reader, "--old-pins", str(pins))["error"]
    )
    assert "schema" in call(capsys, 2, pins, reader, reader)["error"]
    assert (
        "interpreter"
        in call(
            capsys,
            2,
            DEMO / "priority.json",
            reader,
            reader,
            "--new-python",
            str(tmp_path / "missing"),
        )["error"]
    )


@pytest.mark.parametrize("invalid", [b'{"a":1,"a":2}', b'{"a":{"b":1,"b":1}}', b'{"a":NaN}', b"[]"])
def test_invalid_wire(invalid: bytes):
    with pytest.raises(ValueError):
        parse(invalid)


def test_strict_decisions_and_policy():
    assert compare("test", "read", {"x": True}, {"x": 1}).status == "changed"
    assert compare("test", "read", {}, {"x": None}).status == "changed"
    assert compare("test", "read", None, {"x": 1}).status == "rejected"
    invalid_cases: list[dict[str, Any]] = [
        {"expect": {}},
        {"expect": {"x\n": 1}},
        {"old": {"x": False}},
        {"upgrade": "unsupported", "rollback": "unsupported"},
        {"unknown": True},
    ]
    for invalid in invalid_cases:
        with pytest.raises(ValueError):
            Case.model_validate({"input": {}, "expect": {"x": 1}, **invalid})


def test_changed_fact_must_reproduce(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    worker = tmp_path / "other.py"
    worker.write_text("""
import os
def prepare(seed):
    return {"ticket":7,"priority":"urgent","current":True}
def observe(saved):
    return {"ticket":7 if "current" in saved else str(os.getpid()),"priority":"urgent"}
def retry(saved):
    return saved
""")
    report = call(capsys, 2, DEMO / "priority.json", DEMO / "old_job.py", worker)
    assert report["error"] == "unstable replay"


@pytest.mark.parametrize("script", ["check.py", "snapshot.py"])
def test_published_examples_match_the_checker(script: str):
    path = DEMO.parents[1] / "benchmarks/rollback" / script
    subprocess.run([sys.executable, str(path)], check=True, timeout=150)
