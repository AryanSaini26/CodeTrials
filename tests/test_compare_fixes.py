"""Release tests for recorded comparisons and the trusted worker path."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from pydantic import ValidationError

from codetrials.fixes.cli import main
from codetrials.fixes.review import Comparison, first, report
from codetrials.rollback.protocol import Object

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "examples/compare"


def load(name: str) -> Object:
    return json.loads((DEMO / name).read_text())


def test_snapshots_do_not_claim_execution():
    result = report(Comparison.model_validate(load("retrieval.json")))
    assert result["witness"] == "mrr"
    assert [r["path"] for r in result["cases"]] == ["/status", None, "/stage"]
    assert result["basis"] == "source"
    assert result["related"][0]["label"] == "#4778"
    assert {r["guidance"] for r in result["cases"]} == {"open"}
    subprocess.run([sys.executable, "tools/sync_compare.py", "--check"], cwd=ROOT, check=True)


def test_when_proposals_agree_but_a_reviewer_disagrees():
    raw = load("exceptions.json")
    comparison = report(Comparison.model_validate(raw))
    same, different = comparison["cases"]
    assert same["guidance"] == "neither" and same["path"] is None
    assert different["guidance"] == "open"
    assert "8085495362" not in json.dumps(comparison)
    raw["as_of"] = "2026-12-26T05:25:21Z"
    assert report(Comparison.model_validate(raw))["cases"][1]["guidance"] == "left"


def test_scope_and_retirement_prevent_stale_decisions():
    raw = load("exceptions.json")
    record = raw["history"][0]
    for key, value in (
        ("scope", "different"),
        ("version", "other"),
        ("input", {"message": "a"}),
        ("retired", raw["as_of"]),
        ("at", "2027-01-01T00:00:00Z"),
    ):
        updated = {**raw, "history": [{**record, key: value}]}
        result = report(Comparison.model_validate(updated))
        assert result["cases"][0]["guidance"] == "open"
        assert result["cases"][0]["history"] == []
    record["retired"] = "2027-01-01T00:00:00Z"
    result = report(Comparison.model_validate(raw))
    assert result["cases"][0]["guidance"] == "neither"
    assert "retired" not in json.dumps(result)


def test_multiple_reviewers_and_drafts():
    raw = load("exceptions.json")
    early = raw["history"][0]
    raw["history"].append({**early, "by": "Reviewer B", "expected": {"exposes_exception": True}})
    assert report(Comparison.model_validate(raw))["cases"][0]["guidance"] == "conflict"
    early["status"] = "proposed"
    assert report(Comparison.model_validate(raw))["cases"][0]["guidance"] == "both"
    raw["history"][-1]["status"] = "proposed"
    assert report(Comparison.model_validate(raw))["cases"][0]["guidance"] == "proposed"


def test_invalid_or_missing_evidence():
    raw = load("exceptions.json")
    record = raw["history"][0]
    for update in (
        {"as_of": "2026-10-31"},
        {"as_of": "2026-02-30T00:00:00Z"},
        {"history": [{**record, "retired": record["at"]}]},
        {"cases": raw["cases"] * 2},
        {"cases": [{**raw["cases"][0], "left": None}]},
        {"run": "ignored.py"},
    ):
        with pytest.raises(ValidationError):
            Comparison.model_validate({**raw, **update})
    with pytest.raises(ValueError, match="Missing outcomes"):
        report(Comparison.model_validate(load("cart.json")))


def test_pointer_and_typed_json():
    assert first({"a~b": [{"x/y": True}]}, {"a~b": [{"x/y": 1}]}) == "/a~0b/0/x~1y"
    assert first({"a": []}, {"a": [None]}) == "/a/0"
    assert first({"b": None}, {}) == "/b"
    assert first({"a": {}, "b": [True]}, {"b": [True], "a": {}}) is None
    assert first({"b": {}, "status": 1}, {"a": {}, "status": "1"}) == "/status"


def test_private_export_and_real_replay(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    dest = tmp_path / "test_checkout.py"
    left = str(DEMO / "unique.py")
    right = str(DEMO / "all_items.py")
    args = [
        str(DEMO / "cart.json"),
        "--left",
        left,
        "--right",
        right,
        "--reduce",
        "16",
        "--json",
        "--test",
        str(dest),
        "--case",
        "reduced",
        "--choose",
        "right",
    ]
    main(args)
    result = json.loads(capsys.readouterr().out)
    recorded = load("cart-report.json")
    assert result["cases"] == recorded["cases"]
    for side in ("left", "right"):
        assert (
            result["builds"][side]["adapter_sha256"] == recorded["builds"][side]["adapter_sha256"]
        )
    assert result["witness"] == "reduced"
    assert result["cases"][-1]["input"] == {"cents": [150, 150]}
    assert result["builds"]["processes_per_side"] == 2
    if os.name == "posix":
        assert dest.stat().st_mode & 0o077 == 0
    with pytest.raises(SystemExit, match="2"):
        main(args)
    for file, expected in [(left, 1), (right, 0)]:
        env = dict(
            os.environ, PYTEST_DISABLE_PLUGIN_AUTOLOAD="1", PYTEST_ADDOPTS="", CT_ADAPTER=file
        )
        actual = subprocess.run(
            [sys.executable, "-m", "pytest", str(dest)], cwd=tmp_path, env=env, capture_output=True
        )
        assert actual.returncode == expected


def test_cli_history_and_selection(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    data = load("exceptions.json")
    history = tmp_path / "ledger.json"
    history.write_text(json.dumps({"history": data.pop("history")}))
    fixture = tmp_path / "case.json"
    fixture.write_text(json.dumps(data))
    main([str(fixture), "--history", str(history), "--as-of", "2026-12-26T05:25:21Z"])
    assert 'type "/exposes_exception" left' in capsys.readouterr().out
    for options in (
        ["--left", "missing.py"],
        ["--reduce", "5"],
        ["--test", str(tmp_path / "bad.py")],
        ["--timeout", "nan"],
        ["--reduce", "1000"],
        ["--choose", "right"],
    ):
        with pytest.raises(SystemExit, match="2"):
            main([str(fixture), *options])


def test_adapter_failure_is_not_a_proposal(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    bad = tmp_path / "bad.py"
    for body in (
        "return None",
        "raise RuntimeError('private_detail')",
        "return {'pid': __import__('os').getpid()}",
    ):
        bad.write_text(f"def observe(value): {body}")
        with pytest.raises(SystemExit, match="2"):
            main([str(DEMO / "cart.json"), "--left", str(bad), "--right", str(DEMO / "unique.py")])
        capture = capsys.readouterr()
        assert not capture.out and "private_detail" not in capture.err


def test_replay_an_omitted_input(capsys: pytest.CaptureFixture[str]):
    args = [
        str(DEMO / "cart.json"),
        "--left",
        str(DEMO / "unique.py"),
        "--right",
        str(DEMO / "all_items.py"),
        "--history",
        str(DEMO / "history.json"),
        "--replay-history",
        "--json",
    ]
    main(args)
    result = json.loads(capsys.readouterr().out)
    assert result["witness"] == "prior-1"
    assert result["cases"][-1]["guidance"] == "right"
    assert result["cases"][-1]["input"] == {"cents": [75, 75]}
    main([*args, "--as-of", "2026-12-20T00:00:00Z"])
    assert len(json.loads(capsys.readouterr().out)["cases"]) == 2
    with pytest.raises(SystemExit, match="2"):
        main([str(DEMO / "retrieval.json"), "--replay-history"])
