"""Regression coverage for approved source-to-sibling transfers."""

from __future__ import annotations

import ast
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from codetrials.rollback.protocol import Object
from codetrials.rules.cli import main
from codetrials.rules.model import LIMIT, decode, pytest_source, review
from codetrials.rules.siblings import operations, rank

SAMPLES = Path(__file__).resolve().parents[1] / "examples/rules"
PLAN = SAMPLES / "timer.json"


def observed() -> Object:
    report = decode(PLAN.read_bytes())
    for item in report["rule"]["probes"]:
        for name in ("source", "target"):
            report["observed"][name][item["id"]] = item["expected"].copy()
    return report


def test_verdict_matrix_and_exact_types() -> None:
    report = observed()
    assert review(report)["exit"] == 0
    data = report["observed"]
    data["target"]["mixed"]["count"] = 4
    data["source"]["zero"]["count"] = 8
    data["tested"]["positive"] = False
    data["target"]["negative"]["count"] = False
    report["rule"]["probes"][1]["exception"] = "intentional"
    result = review(report)
    assert result["exit"] == 2
    assert result["counts"] == {
        "behavior_gap": 2,
        "test_gap": 1,
        "exception": 1,
        "unverified": 1,
        "verified": 0,
    }
    assert result["results"][0]["different"] == ["count"]
    assert result["results"][2]["reason"] == "source"
    source = pytest_source(report)
    ast.parse(source)
    assert "default" not in source
    assert "intentional" not in source
    assert "demo" not in source


def test_draft_and_missing_or_waived_probes_do_not_certify() -> None:
    report = observed()
    report["rule"]["reviewer"] = None
    assert review(report)["counts"]["unverified"] == 5
    with pytest.raises(ValueError):
        pytest_source(report)
    report = observed()
    del report["observed"]["tested"]["zero"]
    del report["observed"]["target"]["mixed"]["count"]
    result = review(report)
    assert result["results"][0]["missing"] == ["count"]
    assert result["results"][2]["reason"] == "coverage"
    for probe in report["rule"]["probes"]:
        probe["exception"] = "waived"
    assert review(report)["exit"] == 2


@pytest.mark.parametrize("bad", [b"[]", b"123", b'{"x":1,"x":2}', b" " * (LIMIT + 1)])
def test_bounded_parser(bad: bytes) -> None:
    with pytest.raises(ValueError):
        decode(bad)


@pytest.mark.parametrize("bad", [1.2, 2**53, [False], [0] * 33, None, {}, "\n", "x" * 241])
def test_reject_ambiguous_or_unbounded_values(bad: object) -> None:
    report = observed()
    report["rule"]["probes"][0]["input"]["values"] = bad
    with pytest.raises(ValueError):
        review(report)


def test_reject_duplicate_inputs_ids_and_unknown_observations() -> None:
    for field in ("id", "input"):
        report = observed()
        probes = report["rule"]["probes"]
        probes[1][field] = probes[0][field]
        with pytest.raises(ValueError):
            review(report)
    report = observed()
    report["observed"]["tested"]["another"] = False
    with pytest.raises(ValueError):
        review(report)


def test_siblings_ast_ranking_never_imports(tmp_path: Path) -> None:
    p = tmp_path / "sample.py"
    p.write_text(
        "raise RuntimeError()\n"
        "class Summary:\n def record(self, values): return sum(values)\n"
        "class Timer:\n def record(self, values): return sum(values)\n"
        "def other(): pass\n"
    )
    items = operations(p)
    assert len(items) == 3
    ranked = rank(items[0], items)
    assert len(ranked) == 1
    assert ranked[0][0].name == "Timer.record"
    assert ranked[0][2] == ["call.sum", "name.record", "param.values"]


def test_freeze_removes_evidence_and_rejects_plan_drift(tmp_path: Path) -> None:
    frozen = tmp_path / "rule.json"
    main([str(PLAN), "--approve", "reviewer-1", "--save", str(frozen)])
    data = decode(frozen.read_bytes())
    assert data["observed"] == {"tested": {}, "source": {}, "target": {}}
    assert data["rule"]["reviewer"] == "reviewer-1"
    with pytest.raises(SystemExit) as exc:
        main([str(PLAN), "--lock", str(frozen)])
    assert exc.value.code == 2
    with pytest.raises(SystemExit) as exc:
        main([str(PLAN), "--save", str(frozen)])
    assert exc.value.code == 2
    assert decode(frozen.read_bytes()) == data


def test_capture_isolated_regression_and_repair(tmp_path: Path) -> None:
    saved = tmp_path / "first.json"
    test = tmp_path / "test_review.py"
    args = [str(PLAN), "--source", str(SAMPLES / "summary.py"), "--target"]
    with pytest.raises(SystemExit) as exc:
        main([*args, str(SAMPLES / "first.py"), "--save", str(saved), "--pytest", str(test)])
    assert exc.value.code == 1
    assert review(decode(saved.read_bytes()))["counts"]["behavior_gap"] == 2
    main([*args, str(SAMPLES / "rule_target.py")])
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1"}
    for file, code in (("first.py", 1), ("rule_target.py", 0)):
        shutil.copyfile(SAMPLES / file, tmp_path / "rule_target.py")
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", str(test)],
            cwd=tmp_path,
            capture_output=True,
            text=True,
            env=env,
        )
        assert proc.returncode == code, proc.stdout + proc.stderr


def test_replay_chat_and_missing_adapter_result(tmp_path: Path) -> None:
    plan = SAMPLES / "reconnect.json"
    saved = tmp_path / "observed.json"
    args = [str(plan), "--source", str(SAMPLES / "connected.py"), "--target"]
    with pytest.raises(SystemExit) as exc:
        main([*args, str(SAMPLES / "resume.py"), "--save", str(saved)])
    assert exc.value.code == 1
    assert review(decode(saved.read_bytes()))["counts"]["behavior_gap"] == 4
    main([*args, str(SAMPLES / "resumed.py")])
    missing = tmp_path / "missing.py"
    missing.write_text("def observe(inputs): return None\n")
    with pytest.raises(SystemExit) as exc:
        main([str(saved), "--source", str(SAMPLES / "connected.py"), "--target", str(missing)])
    assert exc.value.code == 2


def test_minimize_nonempty_subset_without_transferring_approval(tmp_path: Path) -> None:
    from codetrials.rules.shrink import subsets

    assert list(subsets([1, 1, 2])) == [[1], [2], [1, 1], [1, 2]]
    draft = tmp_path / "smaller.json"
    main(
        [
            str(PLAN),
            "--shrink",
            "mixed",
            "values",
            "--source",
            str(SAMPLES / "summary.py"),
            "--target",
            str(SAMPLES / "first.py"),
            "--save",
            str(draft),
        ]
    )
    report = decode(draft.read_bytes())
    assert report["rule"]["probes"][0]["input"]["values"] == [-5]
    assert report["rule"]["reviewer"] is None
    assert report["observed"]["source"]["mixed"] == {"buckets": 0, "count": 0}
    assert report["observed"]["target"]["mixed"] == {"buckets": 0, "count": 1}
    assert review(report)["exit"] == 2


def test_minimize_requires_reproducible_failure(tmp_path: Path) -> None:
    draft = tmp_path / "none.json"
    with pytest.raises(SystemExit) as exc:
        main(
            [
                str(PLAN),
                "--shrink",
                "mixed",
                "values",
                "--source",
                str(SAMPLES / "summary.py"),
                "--target",
                str(SAMPLES / "rule_target.py"),
                "--save",
                str(draft),
            ]
        )
    assert exc.value.code == 2
    assert not draft.exists()
