import csv
import json
from pathlib import Path
from typing import Any

import pytest

from codetrials.harness import Run, audit, main

ROOT = Path(__file__).parents[1] / "benchmarks" / "official"


def inputs() -> tuple[list[Run], list[dict[str, str]]]:
    runs = json.loads((ROOT / "comparison.json").read_text())["runs"]
    with (ROOT / "controls.csv").open() as f:
        return [Run.model_validate(r) for r in runs], list(csv.DictReader(f))


def test_replay_offline(capsys: pytest.CaptureFixture[str]) -> None:
    main([str(ROOT / "comparison.json"), str(ROOT / "controls.csv")])
    report = json.loads(capsys.readouterr().out)
    assert report["scored"] == report["published_agreement"] == 50
    assert report["issues"] == 10 and report["resolved"] == 43
    assert [r["reason"] for r in report["failures"]] == ["repair"] * 7


@pytest.mark.parametrize("bad", ["missing", "duplicate", "control", "partial", "row"])
def test_reject_invalid_grid(bad: str) -> None:
    runs, controls = inputs()
    if bad == "missing":
        runs.pop()
    elif bad == "duplicate":
        runs.append(runs[-1])
    elif bad == "control":
        controls[0]["baseline"] = "pass"
    elif bad == "partial":
        controls.pop()
    else:
        controls.append(controls[0])
    with pytest.raises(ValueError):
        audit(runs, controls)


@pytest.mark.parametrize(
    "field,value",
    [
        ("image_id", "sha256:" + "0" * 64),
        ("dataset", "0" * 40),
        ("base", "0" * 40),
        ("patch", "1" * 64),
        ("verdict", "resolved"),
        ("PASS_TO_PASS", [9, 0]),
        ("FAIL_TO_PASS", [-1, 2]),
        ("published", True),
    ],
)
def test_invalid_observation(field: str, value: Any) -> None:
    runs, controls = inputs()
    with pytest.raises(ValueError):
        runs[1] = Run.model_validate({**runs[1].model_dump(), field: value})
        audit(runs, controls)


def test_identifies_new_breakage() -> None:
    runs, controls = inputs()
    runs[1] = Run.model_validate(
        {**runs[1].model_dump(), "FAIL_TO_PASS": [1, 0], "PASS_TO_PASS": [1, 1]}
    )
    assert any(f["reason"] == "regression" for f in audit(runs, controls)["failures"])


def test_invalid_file_exits_two(tmp_path: Path) -> None:
    with pytest.raises(SystemExit) as error:
        main([str(tmp_path / "absent"), str(ROOT / "controls.csv")])
    assert error.value.code == 2
