"""A passing tool response can still be the wrong request."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from codetrials.agent_check.check import Suite
from codetrials.agent_check.cli import main
from codetrials.agent_check.verdict import mismatches

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "examples/agent-check"
GOOD = DEMO / "preserve.py"
BAD = DEMO / "drop_null.py"


def check(
    capsys: pytest.CaptureFixture[str], expected: int, old: Path, new: Path, *args: str
) -> dict[str, Any]:
    argv = [str(DEMO / "expenses.json"), "--old", str(old), "--new", str(new), "--json", *args]
    if expected:
        with pytest.raises(SystemExit) as exit_info:
            main(argv)
        assert exit_info.value.code == expected
    else:
        main(argv)
    captured = capsys.readouterr()
    assert not captured.err
    assert all(word not in captured.out for word in ("private_marker", "category", "rows"))
    return json.loads(captured.out)


def test_control_and_portable_pytest(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    folder = tmp_path / "witness"
    summary = tmp_path / "job.md"
    report = check(capsys, 1, GOOD, BAD, "--export", str(folder), "--summary", str(summary))
    assert report["requests"][0] == {
        "name": "uncategorized",
        "status": "regressed",
        "old": [],
        "new": ["restored", "arguments", "outcome"],
    }
    assert [row["status"] for row in report["requests"][1:]] == ["passed"] * 3
    assert "restored, arguments, outcome" in summary.read_text()
    assert json.loads((folder / "request.json").read_text())["request"]["arguments"] == {
        "category": None
    }
    assert (folder / ".gitignore").read_text().strip() == "*"
    assert "already exists" in check(capsys, 2, GOOD, BAD, "--export", str(folder))["error"]
    args = [sys.executable, "-m", "pytest", "-q", str(folder / "test_contract.py")]
    env = {**os.environ, "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1", "PYTEST_ADDOPTS": ""}
    assert subprocess.run(args, cwd=tmp_path, env=env, capture_output=True).returncode == 1
    (folder / "adapter.py").write_bytes(GOOD.read_bytes())
    subprocess.run(args, cwd=tmp_path, env=env, capture_output=True, check=True)


def test_both_wrong_does_not_pass(capsys: pytest.CaptureFixture[str]):
    report = check(capsys, 1, BAD, BAD)
    assert report["requests"][0]["status"] == "still_failing"
    repaired = check(capsys, 0, BAD, GOOD)
    assert repaired["requests"][0]["status"] == "repaired"
    assert repaired["status"] == "passed"


def test_checkpoints_and_duplicate_calls():
    request = {"arguments": {"count": 1}, "expect": {"rows": [1]}}
    trace = {
        "admitted": True,
        "approved": {"count": True},
        "restored": {"count": 1},
        "calls": [{"count": 1}, {"count": 1}],
        "outcome": {"rows": [1]},
    }
    assert mismatches(request, True, trace) == ["approved", "call_count"]
    assert mismatches(request, True, {"admitted": False}) == ["schema"]
    with pytest.raises(ValueError):
        mismatches(request, False, trace)
    with pytest.raises(ValueError):
        mismatches(request, True, {**trace, "calls": {}})
    with pytest.raises(ValueError):
        mismatches(request, True, {"admitted": False, "calls": []})


def test_server_error_and_schema_rejection_are_distinct():
    req = {"arguments": {"kind": "email"}, "expect": None, "admitted": False}
    assert mismatches(req, False, {"admitted": False}) == []
    trace: dict[str, Any] = {"admitted": True, "calls": [], "outcome": None}
    assert mismatches(req, False, trace) == ["schema"]
    assert mismatches({**req, "admitted": True}, False, trace) == ["call_count"]


def test_inconclusive_on_missing_evidence(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    adapter = tmp_path / "test.py"
    for source, expected in [
        ("def direct(args): return None", "direct"),
        ("raise RuntimeError('private_marker')", "setup"),
        ("def trace(args): return {'admitted':True}", "incomplete"),
        ("def trace(args): return {'admitted':False,'lost':'private_marker'}", "incomplete"),
        (
            "def trace(args):\n import os\n return {'admitted':True,'approved':args,"
            "'restored':args,'calls':[args],'outcome':{'pid':os.getpid()}}",
            "varied",
        ),
    ]:
        adapter.write_text(GOOD.read_text() + "\nprint('private_marker')\n" + source)
        report = check(capsys, 2, GOOD, adapter)
        assert report["status"] == "inconclusive"
        assert expected in report["error"]
    assert "repeats" in check(capsys, 2, GOOD, BAD, "--repeats", "1")["error"]
    pins = tmp_path / "pins.txt"
    pins.write_text("pydantic==0.0.1")
    assert "pin" in check(capsys, 2, GOOD, BAD, "--old-pins", str(pins))["error"]


def test_suite_rejects_ambiguous_controls():
    req = {"name": "first", "arguments": {}, "expect": {"rows": [1]}}
    for rows in ([], [req, req], [{**req, "admitted": False}], [{**req, "name": "bad | id"}]):
        with pytest.raises(ValueError):
            Suite.model_validate({"requests": rows})


def test_published_results_match_browser_and_pins():
    import hashlib
    import runpy

    bench = ROOT / "benchmarks/agent-check"
    browser = ROOT / "frontend/public/agent-check/runs.mjs"
    assert runpy.run_path(str(bench / "publish.py"))["render"]() == browser.read_text()
    for name, script, previous, candidate, verdict in (
        ("agents", "strict_sdk.py", "oa0.28.0", "oa0.29.0", "passed"),
        ("fastmcp-regression", "tagged.py", "fm3.4.2", "fm3.4.3", "failed"),
        ("fastmcp-fix", "tagged.py", "fm4.2.11", "fm4.2.12", "passed"),
    ):
        data = json.loads((bench / f"{name}.json").read_text())
        assert data["status"] == verdict and data["repeats"] == 5
        for side, env in (("old", previous), ("new", candidate)):
            build = data["environments"][side]
            pins = (bench / "pins" / f"{env}.txt").read_text().encode()
            assert build["pins_sha256"] == hashlib.sha256(pins).hexdigest()
            source = (DEMO / script).read_text().encode()
            assert build["adapter_sha256"] == hashlib.sha256(source).hexdigest()
