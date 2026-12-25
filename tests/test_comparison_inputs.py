"""Verify the frozen comparison and reject invalid pairs even under python -O."""

import csv
from pathlib import Path
from runpy import run_path

import pytest

ROOT = Path(__file__).parents[1] / "benchmarks/paired"
compare = run_path(str(ROOT / "compare_context.py"))["paired_changes"]


def read() -> list[dict[str, str]]:
    with (ROOT / "context-results.csv").open(newline="", encoding="utf8") as handle:
        return list(csv.DictReader(handle))


def test_matches_by_identity() -> None:
    assert compare(read()[::-1]) == {
        "both": 15,
        "gain": 9,
        "loss": 8,
        "miss": 42,
        "unscored": 26,
    }


@pytest.mark.parametrize(
    "override",
    [
        {"bytes": "8193"},
        {"query_sha256": "different"},
        {"fix": ""},
        {"eligible": "2"},
        {"pack_propose_us": "-1"},
        {"proposed": "0", "on_line": "1"},
        {"mode": "unknown"},
    ],
)
def test_bad_trial(override: dict[str, str]) -> None:
    rows = read()[:4]
    for invalid in (rows[:3], rows + rows[:1], [rows[0] | override, *rows[1:]]):
        with pytest.raises(ValueError):
            compare(invalid)
