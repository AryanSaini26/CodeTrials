"""Reproduce the independent DRR label comparison without running third-party code."""

import csv
import hashlib
import json
import statistics
import subprocess
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

from codetrials.advisory import Observation, summarize
from codetrials.triage import review

PIN = "02561f4e2208e1c9809532bd214eda0b7233ba3d"
RULES = "f8c65550b1a7e2869062fcded3cfb356eb851275c102a3f8110e774550e27928"


def main(root):
    sha = subprocess.check_output(["git", "-C", root, "rev-parse", "HEAD"], text=True).strip()
    if sha != PIN:
        raise ValueError("use the pinned DRR checkout")
    src = Path(__file__).parents[2] / "src/codetrials/triage.py"
    if hashlib.sha256(src.read_bytes()).hexdigest() != RULES:
        raise ValueError("triage rules changed")
    with (root / "statistics/patches_overview.csv").open() as f:
        rows = list(csv.DictReader(f))
    assert Counter(r["dataset"] for r in rows) == {"Dcorrect": 257, "Doverfitting": 381}
    labels = defaultdict(set)
    samples = {}
    for r in rows:
        p = (root / "Patches" / r["url_link"].split("/Patches/")[1]).resolve()
        if not p.is_relative_to((root / "Patches").resolve()):
            raise ValueError("invalid source path")
        raw = p.read_bytes()
        key = hashlib.sha256(raw).hexdigest()
        labels[key].add(r["dataset"])
        samples[key] = raw
    predictions = {}
    elapsed = []
    reasons = Counter()
    for key, raw in sorted(samples.items()):
        start = time.perf_counter_ns()
        try:
            signals = review(raw.decode())
        except ValueError:
            predictions[key] = "unknown"
        else:
            predictions[key] = "flag" if signals else "pass"
            reasons.update(signals)
        elapsed.append(time.perf_counter_ns() - start)
    outcomes = [
        Observation(
            case=k,
            verdict=v,
            regression=("Doverfitting" in labels[k]) if len(labels[k]) == 1 else None,
        )
        for k, v in predictions.items()
    ]
    print(
        json.dumps(
            dict(
                rows=len(rows),
                duplicate_rows=len(rows) - len(samples),
                signals=reasons,
                counts=summarize(outcomes),
            ),
            sort_keys=True,
        )
    )
    print(
        "median_us",
        statistics.median(elapsed) / 1000,
        "p95_us",
        sorted(elapsed)[(95 * len(elapsed) - 1) // 100] / 1000,
        "total_ms",
        sum(elapsed) / 1e6,
    )


if __name__ == "__main__":
    main(Path(sys.argv[1]))
