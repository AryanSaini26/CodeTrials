"""Recompute paired outcomes for the two published models offline."""
import json
from itertools import product
from pathlib import Path

from codetrials.paired_report import compare, read_rows

HERE = Path(__file__).parent


def read(filename):
    return json.loads((HERE / filename).read_text())


def report(filename):
    data = read(filename)
    indexed = {(r["case"], r["sha"]): r for r in data["checks"]}
    assert len(indexed) == len(data["checks"])
    assert set(indexed) == {(r["case"], r["sha"]) for r in data["rows"]
                            if r["status"] == "verified"}
    assert len(data["rows"]) == 210
    for row in data["rows"]:
        if row["status"] != "verified":
            assert "strict" not in row
            continue
        check = indexed[row["case"], row["sha"]]
        base, ref, patch = (check[k] for k in ("parent", "reference", "candidate"))
        assert ref["green"] and ref["n"] == ref["passed"]
        assert base["ids"] == ref["ids"] and base["failed"] > 0
        assert base["passed"] + base["failed"] == ref["n"]
        expected = patch["green"] and patch["ids"] == ref["ids"] and patch["passed"] == ref["n"]
        assert row["strict"] is check["strict"] is expected
        if expected:
            probes = check["probes"]
            assert probes["count"] >= probes["parent_misses"] > 0
            assert 0 <= probes["candidate_misses"] <= probes["count"]
            assert row["behavior"] is (probes["candidate_misses"] == 0)
    direct = read_rows(read("diagnostic-results.json"), "direct", None)
    shuffled = read_rows(read("structured-results.json"), "selection", "stratum")
    assert set(direct) == set(product(read("cases.json"), ("lexical", "stratum"), (11, 29, 47)))
    assert set(shuffled) == {item for item in direct if item[1] == "stratum"}
    for mode in ("completion", "few_shot", "shuffled", "guided", "prior_only"):
        baseline = direct if mode in ("completion", "few_shot") else shuffled
        summary = compare(baseline, read_rows(data, mode, None))
        print(data["model"], mode, summary["after"], "gained", summary["gained"],
              "lost", summary["lost"])


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    report("completion-results.json")
    report("larger-results.json")
    from compare_context import audit

    audit()
