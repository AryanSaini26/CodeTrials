"""Validate the published snapshots without executing patches or downloading models."""
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent


def main():
    cases = json.loads((HERE.parent / "paired/cases.json").read_text())
    dev = json.loads((HERE / "development.json").read_text())
    fresh = json.loads((HERE / "holdout.json").read_text())
    assert len(dev) == len(cases) == len({x["case"] for x in dev})
    assert {x["case"] for x in dev} == set(cases)
    for row in dev:
        parent, oracle, candidate = (row[k] for k in ("parent", "upstream", "patch"))
        assert parent["control"] and not parent["oracle"] and parent["failed"] > 0
        assert not parent["green"]
        assert len({s["suite"] for s in (parent, oracle, candidate)}) == 1
        for run in (oracle, candidate):
            assert run["control"] and run["oracle"] and run["green"]
            assert run["failed"] == 0 and run["passed"] == run["collected"] > 0
        assert row["status"] == "pass"
        assert row["edit"]["after"] != row["edit"]["before"]
    assert sum(len(x["edit"]["after"].splitlines()) == 1 for x in dev) == 5
    assert len(fresh) == len({x["name"] for x in fresh}) == 31
    counts = Counter(x["status"] for x in fresh)
    assert counts == {
        "no_patch": 15, "pass": 9, "overfit": 2,
        "unsupported_reference": 4, "no_visible_failure": 1,
    }
    for row in fresh:
        if row["status"] in {"pass", "overfit"}:
            assert 1 <= row["rank"] <= 200 and row["train"] and row["test"]
            assert len(row["digest"]) == 64
    print("Development: 10/10, five single-line. Transfer: 9/31 attempted, 9/26 eligible.")


if __name__ == "__main__":
    main()
