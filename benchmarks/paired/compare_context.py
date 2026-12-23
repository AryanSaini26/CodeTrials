"""Audit complete cohorts before comparing retrieval or generation budgets."""

import argparse
import csv
import json
import statistics
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).parent


def audit():
    with (HERE / "context-results.csv").open() as f:
        rows = list(csv.DictReader(f))
    groups = defaultdict(list)
    for r in rows:
        assert 0 < int(r["bytes"]) <= 8192
        assert int(r["on_line"]) <= int(r["visible"]) <= int(r["eligible"])
        groups[r["repo"], r["issue"]].append(r)
    assert len(groups) == 100 and len({k[0] for k in groups}) == 6
    modes = ["rg", "bm25", "fused", "adaptive"]
    for batch in groups.values():
        assert Counter(r["mode"] for r in batch) == Counter(modes)
        for key in ["base", "fix", "query_sha256", "eligible"]:
            assert len({r[key] for r in batch}) == 1
    for mode in modes:
        subset = [r for r in rows if r["mode"] == mode]
        totals = {
            k: sum(int(r[k]) for r in subset)
            for k in ["eligible", "visible", "proposed", "on_line", "exact_file"]
        }
        ms = statistics.median(int(r["pack_propose_us"]) for r in subset) / 1000
        print(mode, totals, "median pack and propose ms", ms)
    data = json.loads((HERE / "price-results.json").read_text())
    assert data["inputs"] == 25000 and data["ledger"]["mismatches"] == 0
    assert [data[m]["mismatches"] for m in ["float", "early", "truncate"]] == [16, 3844, 12513]


def model_cost(data, in_rate=None, out_rate=None):
    """Rates per million tokens, supplied by caller. Preserve absent timing as unknown."""
    checks = {(r["case"], r["sha"]) for r in data["checks"] if r["strict"]}
    records = [r for r in data["rows"] if r["mode"] != "prior_only"]
    indexed = {(r["case"], r["method"], r["mode"], r["seed"]): r for r in records}
    if len(indexed) != len(records):
        raise ValueError("duplicate attempt")
    counts = [sum(r[k] for r in records) for k in ["input_tokens", "output_tokens"]]
    cost = (
        None if None in (in_rate, out_rate) else (counts[0] * in_rate + counts[1] * out_rate) / 1e6
    )
    latency = [r.get("latency_ms") for r in records]
    result = dict(
        model=data["model"],
        attempts=len(records),
        strict=sum(r["status"] == "verified" and (r["case"], r["sha"]) in checks for r in records),
        input_tokens=counts[0],
        output_tokens=counts[1],
        estimated_cost=cost,
        median_ms=statistics.median(latency) if None not in latency else None,
    )
    print(json.dumps(result))
    return indexed


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--rates", nargs=4, type=float, metavar=("SMALL_IN", "SMALL_OUT", "LARGE_IN", "LARGE_OUT")
    )
    args = parser.parse_args()
    audit()
    cohorts = []
    for i, name in enumerate(("completion", "larger")):
        data = json.loads((HERE / (name + "-results.json")).read_text())
        cohorts.append(model_cost(data, *(args.rates or [None] * 4)[2 * i : 2 * i + 2]))
    assert cohorts[0].keys() == cohorts[1].keys()
