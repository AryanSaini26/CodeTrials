"""Audit complete cohorts before comparing retrieval or generation budgets."""

import argparse
import csv
import json
import statistics
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).parent


MODES = ("rg", "bm25", "fused", "adaptive")


def paired_changes(rows):
    """Join by issue, never by line number. Keep these checks active under python -O."""
    groups = defaultdict(dict)
    for r in rows:
        key = r["repo"], r["issue"]
        if not all(key) or r["mode"] not in MODES or r["mode"] in groups[key]:
            raise ValueError(f"Invalid or duplicate pair for {key}")
        if not 0 < int(r["bytes"]) <= 8192 or int(r["pack_propose_us"]) < 0:
            raise ValueError(f"Invalid byte count or duration for {key}")
        flags = ("eligible", "visible", "proposed", "on_line", "exact_file")
        if any(r[f] not in ("0", "1") for f in flags):
            raise ValueError(f"Invalid outcome for {key}")
        if (
            not r["on_line"] <= r["visible"] <= r["eligible"]
            or max(r["on_line"], r["exact_file"]) > r["proposed"]
        ):
            raise ValueError(f"Contradictory outcome for {key}")
        groups[key][r["mode"]] = r
    if not groups:
        raise ValueError("Empty comparison")
    outcomes = Counter()
    for key, batch in groups.items():
        if batch.keys() != set(MODES):
            raise ValueError(f"Incomplete modes for {key}")
        for field in ("base", "fix", "query_sha256", "eligible"):
            if not batch["fused"][field] or len({r[field] for r in batch.values()}) != 1:
                raise ValueError(f"Mismatched {field} for {key}")
        if batch["fused"]["eligible"] == "0":
            outcomes["unscored"] += 1
            continue
        pair = batch["fused"]["visible"] + batch["adaptive"]["visible"]
        outcomes[{"01": "gain", "10": "loss", "11": "both", "00": "miss"}[pair]] += 1
    return outcomes


def audit():
    with (HERE / "context-results.csv").open() as f:
        rows = list(csv.DictReader(f))
    counts = paired_changes(rows)
    if counts.total() != 100 or len({r["repo"] for r in rows}) != 6:
        raise ValueError("Incomplete frozen comparison")
    print("Adaptive vs fused", dict(counts))
    modes = MODES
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
