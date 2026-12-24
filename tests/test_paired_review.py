import json
import sys
from pathlib import Path

import pytest
from pydantic import ValidationError

from codetrials.paired_review import Record, compare, main


def test_alignment_and_abstention() -> None:
    rows = [
        Record(case=str(i), suite="s", status="passed" if i != 3 else "absent") for i in range(4)
    ]
    result = compare(
        rows,
        [
            Record(case="2", suite="s", status="absent"),
            Record(case="3", suite="s", status="passed"),
            Record(case="1", suite="s", status="incomplete"),
            Record(case="0", suite="s", status="failed"),
        ],
    )
    assert result["net"] == -2
    assert result["observed_regressions"] == ["0"]
    assert result["lost_pass"] == ["0", "1", "2"]
    assert result["incomplete_either"] == ["1"]
    assert result["gained_pass"] == ["3"]
    for bad in [
        [],
        rows[:-1],
        [*rows, rows[0]],
        [rows[0].model_copy(update={"suite": "z"}), *rows[1:]],
    ]:
        with pytest.raises(ValueError):
            compare(rows, bad)
    with pytest.raises(ValidationError):
        Record(case=" ", suite="s", status="passed")


def test_paired_cli(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    for status in ("passed", "failed"):
        (tmp_path / status).write_text(json.dumps([dict(case="x", suite="s", status=status)]))
    argv = ["review", str(tmp_path / "passed"), str(tmp_path / "failed")]
    monkeypatch.setattr(sys, "argv", argv)
    main()
    monkeypatch.setattr(sys, "argv", [*argv, "--fail-on-loss"])
    with pytest.raises(SystemExit) as exc:
        main()
    assert exc.value.code == 1


def test_frozen_expanded_selector_replay() -> None:
    root = Path(__file__).resolve().parents[1] / "benchmarks" / "transfer"
    audit = {
        r["task_id"]: r for r in json.loads((root / "expanded-audit.json").read_text())["rows"]
    }
    rows = json.loads((root / "expanded-results.json").read_text())["rows"]

    def records(mode: str) -> list[Record]:
        out: list[Record] = []
        for r in rows:
            key = r["task_id"]
            status = (
                audit[key][mode]
                if r[mode + "_pass"]
                else ("standard_failed" if r[mode] else "absent")
            )
            out.append(Record(case=key, suite="expanded", status=status))
        return out

    report = compare(records("first"), records("model"))
    assert report["tasks"] == 164
    assert report["baseline_passes"] == 61
    assert report["candidate_passes"] == 67
    assert report["net"] == 6
    assert report["observed_regressions"] == report["lost_pass"]
    assert report["lost_pass"] == ["Python/40", "Python/53"]
    gains = report["gained_pass"]
    assert isinstance(gains, list) and len(gains) == 8
    print(json.dumps(report))


@pytest.mark.parametrize("before", ["passed", "failed", "standard_failed", "incomplete", "absent"])
@pytest.mark.parametrize("after", ["passed", "failed", "standard_failed", "incomplete", "absent"])
def test_review_gate_modes(tmp_path: Path, before: str, after: str) -> None:
    for name, status in (("base", before), ("next", after)):
        (tmp_path / name).write_text(json.dumps([dict(case="x", suite="s", status=status)]))
    argv = [str(tmp_path / "base"), str(tmp_path / "next")]
    for flag, expected in (
        ("--fail-on-regression", before == "passed" and after in ("failed", "standard_failed")),
        ("--fail-on-incomplete", "incomplete" in (before, after)),
        ("--fail-on-loss", before == "passed" and after != "passed"),
    ):
        if expected:
            with pytest.raises(SystemExit) as exc:
                main([*argv, flag])
            assert exc.value.code == 1
        else:
            main([*argv, flag])
