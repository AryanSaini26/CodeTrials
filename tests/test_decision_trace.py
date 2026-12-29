"""Local comparisons, including deliberate regressions and independent controls."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from codetrials.decision_trace import (
    check,
    expected,
    load,
    main,
    plan,
    regression,
    schedules,
)
from codetrials.rollback.protocol import Object

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples/decision-trace"
APPROVAL = EXAMPLES / "approval.json"
GOOD = str(EXAMPLES / "trace_adapter.py")
BAD = str(EXAMPLES / "faulty.py")


def receipt() -> Object:
    return {
        "schema": "stratum.origin.v1",
        "release": "v2",
        "attempt": 1,
        "verdict": "match",
        "matched": 2,
        "mismatched": 0,
        "unknown": 0,
    }


@pytest.mark.parametrize(
    "route,limit", [("modern", 15), ("hosted", 30), ("direct", 10080), ("callback", 10080)]
)
def test_route_expiry(route: str, limit: int) -> None:
    q = {"kind": "approval", "minute": limit - 1, "choice": "allow"}
    assert expected(q, route)["writes"] == 1
    expired = expected({**q, "minute": limit}, route)
    assert expired == {
        "adapter": "allow",
        "gateway": "expired",
        "receiver": "blocked",
        "writes": 0,
        "report": "expired",
    }


def test_retry_denial_and_unknown() -> None:
    trace = load(APPROVAL)
    run = trace["candidate"]
    obs = run["observed"]
    assert check(trace)["first"] == "adapter"
    obs.update(trace["baseline"]["observed"], attempts=2)
    assert check(trace)["verdict"] == "passed"
    obs.update(writes=2)
    assert check(trace)["first"] == "writes"
    obs.update(writes=None, report="unknown")
    assert check(trace)["verdict"] == "inconclusive"
    trace["request"]["choice"] = "deny"
    for side in ("baseline", "candidate"):
        trace[side]["observed"].update(
            adapter="deny", gateway="deny", receiver="deny", writes=0, report="denied", attempts=0
        )
    assert check(trace)["verdict"] == "passed"
    obs.update(writes=1, attempts=1)
    assert check(trace)["first"] == "writes"
    trace["baseline"]["observed"]["adapter"] = "unknown"
    assert check(trace)["verdict"] == "inconclusive"


def test_legal_schedules() -> None:
    assert set(schedules(2)) == {"A+B", "A/B", "B/A"}
    assert schedules(2, "A>B") == ["A/B"]
    assert len(set(schedules(3))) == 13
    assert len(schedules(3, "A>B")) == 5
    assert schedules(3, mode="batch") == ["A+B+C"]
    assert len(plan(3, "none", "per-call")) == 156
    with pytest.raises(ValueError):
        schedules(3, "A>B", "batch")
    trace = load(EXAMPLES / "resume.json")
    trace["request"]["depends"] = "A>B"
    with pytest.raises(ValueError):
        check(trace)


def test_visible_counts_do_not_prove_empty_inbox() -> None:
    trace = load(EXAMPLES / "search.json")
    result = check(trace)
    assert result["first"] == "report"
    assert result["candidate"]["expected"]["report"] == "partial"
    trace["request"]["omitted"] = 0
    assert expected(trace["request"], "direct")["report"] == "none-visible"


def test_stratum_attribution() -> None:
    trace = load(APPROVAL)
    origin = receipt()
    assert check(trace, origin)["verdict"] == "changed"
    assert check(trace, {**origin, "verdict": "unknown", "unknown": 1})["verdict"] == "inconclusive"
    for key, value in [("release", "v3"), ("matched", True), ("unknown", 1), ("extra", 0)]:
        with pytest.raises(ValueError):
            check(trace, {**origin, key: value})


def test_cli_stratum_round_trip(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = tmp_path / "case.json"
    origin = receipt()
    origin.update(mismatched=1, verdict="mismatch")
    path.write_text(json.dumps({"trace": load(APPROVAL), "evidence": origin}))
    for _ in range(2):
        with pytest.raises(SystemExit, match="2"):
            main([str(path)])
        report = json.loads(capsys.readouterr().out)
        assert report["evidence"] == origin and report["first"] == "adapter"
        path.write_text(json.dumps({**report, "verdict": "passed"}))


def test_malformed_or_untrusted_inputs(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = tmp_path / "bad.json"
    for text in ('{"key":1,"key":2}', "!" * 32769, '{"schema":null}', "[{}]"):
        path.write_text(text)
        with pytest.raises(SystemExit, match="2"):
            main([str(path)])
        assert text not in capsys.readouterr().err
    trace = load(APPROVAL)
    for bad in (True, 3, 1.0, "1"):
        trace["candidate"]["observed"]["writes"] = bad
        with pytest.raises(ValueError):
            check(trace)


def test_worker_capture_and_migration(capsys: pytest.CaptureFixture[str]) -> None:
    main([str(APPROVAL), "--old", GOOD, "--new", GOOD])
    assert json.loads(capsys.readouterr().out)["verdict"] == "passed"
    case = str(EXAMPLES / "resume.json")
    with pytest.raises(SystemExit, match="1"):
        main([case, "--old", GOOD, "--new", BAD, "--sweep"])
    result = json.loads(capsys.readouterr().out)
    assert result["sweep"] == {"passed": ["A+B"], "changed": ["A/B", "B/A"], "inconclusive": []}
    assert result["trace"]["candidate"]["observed"]["writes"] == "AAB"
    assert "journal" not in json.dumps(result)
    assert result["first"] == "writes"


def test_reviewed_test_runs_independently(tmp_path: Path) -> None:
    trace = load(APPROVAL)
    exported = regression(trace, "pytest")
    assert "cancel" not in exported and "attempts" not in exported
    shutil.copy(GOOD, tmp_path)
    test = tmp_path / "test_decision.py"
    test.write_text(exported)
    subprocess.run([sys.executable, "-m", "pytest", "-q", test.name], cwd=tmp_path, check=True)


def test_browser_and_cli_share_contract() -> None:
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node is required to check parity with the browser")
    script = """
    import {check,simulate,schedules,regression,parse} from
        './frontend/public/decision-trace/engine.js';
    const traces = ['approval','clock','search','resume','metrics','cleanup'].flatMap(
        key=>[simulate(key,{migrate:true}),simulate(key,{fixed:true})]);
    for(const order of schedules(3,"none","per-call"))
        traces.push(simulate('resume',{calls:3,order}));
    for(const fault of ['lost','retry','duplicate']) traces.push(simulate('approval',{fault}));
    for(const bad of ['{"x":1,"x":2}','{"x":1.0}']) {
        let rejected=false;
        try {parse(bad)} catch {rejected=true}
        if (!rejected) throw new Error("Malformed input accepted");
    }
    for(const t of traces) {
        console.log(JSON.stringify([t,check(t),regression(t,'pytest'),regression(t,'vitest')]))
    }
    """
    result = subprocess.run(
        [node, "--input-type=module", "-e", script],
        cwd=ROOT,
        check=True,
        text=True,
        capture_output=True,
    )
    assert len(result.stdout.splitlines()) == 28
    for row in result.stdout.splitlines():
        trace, output, python, javascript = json.loads(row)
        assert check(trace) == output
        assert regression(trace, "pytest") == python
        assert regression(trace, "vitest") == javascript
