"""Check the identities, split counts and outcomes without executing patches."""

import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1] / "benchmarks" / "transfer"


def read(filename: str) -> Any:
    return json.loads((ROOT / filename).read_text())


def test_refinement_preserves_denominators() -> None:
    original = {row["name"]: row for row in read("holdout.json")}
    report = read("refinement.json")
    rows = report["programs"]
    assert len(rows) == len(original) == 31
    assert {row["name"] for row in rows} == set(original)
    scored = [r for r in rows if "selected" in r]
    assert len(scored) == 11
    for row in rows:
        old = original[row["name"]]
        if "digest" not in old:
            assert row["excluded"] == old["status"]
            continue
        assert old["digest"] == row["original"]
        assert row["selected"] and 1 <= row["tried"] <= report["budget"]
        assert row["withheld"] == old["test"]
        assert row["after_search"] == {"public_failures": 0, "probe_failures": 0}
    assert sum(r["calibration"] for r in scored) == 2994
    assert sum(r["probes"] for r in scored) == 2988
    assert sum(r["withheld"] for r in scored) == 40
    assert sum(r["before"]["probe_failures"] for r in scored) == 176
    assert sum(r["before"]["public_failures"] for r in scored) == 3


def test_challenge_only_scores_frozen_replacements() -> None:
    rows = read("refinement.json")["programs"]
    changed = {r["name"]: r["selected"] for r in rows if r.get("selected") != r.get("original")}
    checks = read("challenge.json")
    assert len(checks) == len(changed) == 2
    assert {r["name"]: r["selected"] for r in checks} == changed
    for row in checks:
        assert row["before"]["count"] == row["refined"]["count"] == 1000
        assert row["refined"]["failed"] == 0
    assert sum(r["before"]["failed"] for r in checks) == 1305
