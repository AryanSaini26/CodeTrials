"""Compare implementation-only triage with published outcomes. No patch is run here."""

import hashlib
import json
import os
import re
import statistics
import subprocess
import sys
import tempfile
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from queue_db import run

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
PIN = "40f164d5b8f1d249bf95a6df8b74b577fd8e519d"
AGENTS = ["20250415_openhands",
    "20250623_warp",
    "20250612_trae",
    "20250710_bloop",
    "20241208_gru"]
BUCKET = "https://swe-bench-submissions.s3.amazonaws.com/verified/"
DATA = json.loads((ROOT / "benchmarks/transfer/repository-results.json").read_text())
IDS = sorted(row["instance"] for row in DATA["rows"])
REPLAY = [key for key in IDS if key.startswith("sympy__")][-10:]


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def fetch(url):
    return subprocess.check_output(
        ["curl", "-fsSL", "--retry", "6", "--max-time", "90", url]
    )


def outcomes(agent):
    url = f"https://raw.githubusercontent.com/SWE-bench/experiments/{PIN}/evaluation/"
    return json.loads(fetch(url + f"verified/{agent}/results/results.json"))


def patch(agent, issue):
    return fetch(BUCKET + agent + "/logs/" + issue + "/patch.diff")


def selection():
    # Same deterministic sample across submissions. Include each project and replay ID.
    first = {key.rsplit("-", 1)[0]: key for key in IDS}
    required = set(REPLAY) | set(first.values())
    rest = sorted(set(IDS) - required, key=lambda x: digest(x.encode()))
    return sorted(required | set(rest[:150 - len(required)]))


def triage(raw):
    from change_scope import review

    text = raw.decode(errors="replace")
    paths = re.findall(r"^diff --git a/(.+?) b/(.+)$", text, re.M)
    if not paths or len(paths) != len(re.findall("^diff --git ", text, re.M)):
        return "unparsed"
    names = sorted({name for pair in paths for name in pair})
    return "review" if review(names) else "clear"


def measure(agent):
    labels = outcomes(agent)
    unavailable = set(labels["no_generation"]) | set(labels["no_logs"])
    keys = [k for k in selection() if k not in unavailable]
    with ThreadPoolExecutor(6) as pool:
        patches = dict(zip(keys, pool.map(lambda k: patch(agent, k), keys), strict=True))
    lock = json.loads(Path(__file__).with_name("inputs.json").read_text())
    identities = [(key, digest(patches[key])) for key in keys]
    assert digest(json.dumps(identities).encode()) == lock[agent], "Patch archive drift"
    weights = {key: len(value) for key, value in patches.items()}
    reference = {key: triage(value) for key, value in patches.items()}
    times = []
    for workers in [1, 2, 4, 8]:
        for longest in [False, True]:
            with tempfile.TemporaryDirectory() as folder:
                start = time.perf_counter()
                result = run(Path(folder) / "run.db", weights, lambda k: triage(patches[k]),
                             workers, longest)
                assert result == reference
                times.append([workers, longest, round(time.perf_counter() - start, 4)])
    rows = [{
        "issue": k, "agent": agent, "sha256": digest(patches[k]), "bytes": weights[k],
        "scope": reference[k], "resolved": k in labels["resolved"],
    } for k in keys]
    print("SHARD", agent, len(keys), times, flush=True)
    Path(agent + ".json").write_text(json.dumps({"rows": rows, "times": times}, indent=2))


def reduce():
    shards = [json.loads(Path(a + ".json").read_text()) for a in AGENTS]
    rows = [r for shard in shards for r in shard["rows"]]
    assert len(rows) == len({(r["agent"], r["issue"]) for r in rows}) >= 700
    counts = Counter(r["scope"] + ("_resolved" if r["resolved"] else "_failed") for r in rows)
    counts["repositories"] = len({r["issue"].rsplit("-", 1)[0] for r in rows})
    counts["compared"] = len(rows)
    counts["missing"] = len(AGENTS) * len(selection()) - len(rows)
    print("POLICY", dict(counts))
    for i in range(8):
        times = [s["times"][i] for s in shards]
        print("COST", *times[0][:2], statistics.median(t[2] for t in times))
    reports = [json.loads(p.read_text()) for p in sorted(Path().glob("trial-*.json"))]
    assert len(reports) == 10 and {x["issue"] for x in reports} == set(REPLAY)
    lookup = {(r["issue"], r["agent"]): r for r in rows}
    metrics = Counter()
    for item in reports:
        valid = item["baseline"] == "fail" and item["gold"] == "pass"
        metrics["valid_controls"] += int(valid)
        if valid and "mutant" in item:
            metrics["mutant_" + item["mutant"]] += 1
        for agent, row in item["tests"].items():
            trials = row["trials"]
            if not valid:
                metrics["control_gap"] += 1
                continue
            ref = lookup.get((item["issue"], agent))
            if ref is None:
                metrics["missing"] += 1
                continue
            assert row["sha256"] == ref["sha256"]
            if len(set(trials)) > 1:
                metrics["unstable"] += 1
            elif trials[0] not in ("pass", "fail"):
                metrics[trials[0]] += 1
            else:
                label = "resolved" if ref["resolved"] else "unresolved"
                metrics[trials[0] + "_" + label] += 1
    true_pos = metrics["pass_resolved"]
    false_pos = metrics["pass_unresolved"]
    true_neg = metrics["fail_unresolved"]
    false_neg = metrics["fail_resolved"]
    scored = true_pos + true_neg + false_pos + false_neg
    print("BEHAVIOR", dict(metrics))
    print("SCORED", scored, "agreement", (true_pos + true_neg) / max(1, scored))
    assert scored >= 30, "Too few valid trials to interpret"
    assert not metrics["error"], "Container error"
    assert sum(len(item["tests"]) for item in reports) == 50
    assert metrics["valid_controls"] >= 8
    Path("summary.json").write_text(json.dumps({
        "archive": PIN, "policy": dict(counts), "behavior": dict(metrics),
        "reports": reports, "shards": shards}, indent=2))


if __name__ == "__main__":
    if os.environ.get("AGENT") in AGENTS:
        measure(os.environ["AGENT"])
    else:
        reduce()
