"""End-to-end checks exercise real Python SDK caches and the installed command."""

import json
from pathlib import Path
from typing import Any

import pytest

from codetrials.release.cli import main

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples/rollout/cache.json"
GATE = ["--fail-on-rejection", "--session-history"]


def test_pinned_rollback_and_staged_recovery(capsys: pytest.CaptureFixture[str]):
    # Ensure the browser ships exactly the captured data used by the CLI.
    published = (ROOT / "frontend/public/rollout/capture.js").read_text()
    assert published == "window.sessionCapture = " + EXAMPLE.read_text().rstrip() + ";\n"
    assert main([*GATE, str(EXAMPLE)]) == 1
    report = json.loads(capsys.readouterr().out)
    assert report["fresh_failures"] == 0
    assert report["verdict"] == "block"
    plans = report["refresh_plans"]
    assert plans["rollback"] == {
        "route": ["current", "bridge", "rollback"],
        "refresh_before": ["bridge"],
        "fix_first": [],
    }
    assert plans["recovery"]["refresh_before"] == []
    rows: list[dict[str, Any]] = report["sessions"]
    assert len(rows) == 9
    assert all(r["refreshed"] == "accepted" and r["in_scope"] for r in rows)
    assert [r for r in rows if r["retained"] != "accepted"] == [
        {
            "cached": "current",
            "serving": "rollback",
            "retained": "missing_structured",
            "refreshed": "accepted",
            "in_scope": True,
        }
    ]
    assert main([*GATE, str(EXAMPLE), "--adjacent-only"]) == 0
    staged = json.loads(capsys.readouterr().out)
    assert staged["verdict"] == "pass" and staged["excluded_failures"] == 1
    assert len(staged["sessions"]) == 9
    assert staged["sessions"][2]["in_scope"] is False


def test_fresh_defect_and_redaction(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    sample = json.loads(EXAMPLE.read_text().replace("lookup", "secretName"))
    del sample["bridge"]
    sample["current"]["reply"]["structuredContent"] = {"result": "private-key"}
    path = tmp_path / "local.json"
    path.write_text(json.dumps(sample))
    assert main([*GATE, str(path)]) == 1
    output = capsys.readouterr()
    assert not output.err and "private-key" not in output.out and "secretName" not in output.out
    report = json.loads(output.out)
    assert report["fresh_failures"] == 1 and len(report["sessions"]) == 4
    assert report["refresh_plans"]["rollback"]["refresh_before"] is None
    assert report["refresh_plans"]["recovery"]["fix_first"] == ["current"]
    assert report["sessions"][0]["refreshed"] == "wrong_shape"
    assert main([*GATE, str(path), "--adjacent-only"]) == 2


@pytest.mark.parametrize(
    ("before", "after"),
    [
        ('"lookup"', '"private-key"'),
        ('"isError": false', '"isError": true'),
        ('"isError": false', '"isError": false, "isError": false'),
        ('"type": "integer"', '"$ref": "https://private-key.invalid/"'),
        ('"result": 16', '"result": 9007199254740992'),
        ('"result": 16', '"result": 1.0'),
        ('"structuredContent": {', '"structuredContent": null, "fake": {'),
        ('"text": "16"', '"other": 1'),
        ('"text": "16"', '"text": "' + "x" * 65536 + '"'),
    ],
)
def test_reject_bad_inputs(
    before: str, after: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
):
    raw = EXAMPLE.read_text()
    assert before in raw
    path = tmp_path / "local.json"
    path.write_text(raw.replace(before, after, 1))
    assert main([*GATE, str(path)]) == 2
    output = capsys.readouterr()
    assert not output.out and "private-key" not in output.err

def test_refresh_needed_at_both_boundaries(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    data = json.loads(EXAMPLE.read_text())
    for stage in ("current", "bridge", "rollback"):
        data[stage]["tool"]["outputSchema"] = {
            "type": "object",
            "properties": {stage: {"type": "integer"}},
            "required": [stage],
        }
        data[stage]["reply"]["structuredContent"] = {stage: 1}
    path = tmp_path / "capture.json"
    path.write_text(json.dumps(data))
    assert main([*GATE, str(path)]) == 1
    plans = json.loads(capsys.readouterr().out)["refresh_plans"]
    assert plans["rollback"]["refresh_before"] == ["bridge", "rollback"]
    assert plans["recovery"]["refresh_before"] == ["bridge", "current"]
