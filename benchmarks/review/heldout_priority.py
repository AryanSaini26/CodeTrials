"""Compare patch priorities under an equal review budget, holding out one project at a time."""

import csv
import hashlib
import json
import math
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

from external_triage import PIN

from codetrials.triage import review


def features(diff):
    """Use only changed lines, never filenames, tool identities or labels."""
    added, removed = [], []
    for line in diff.splitlines():
        if not line.startswith(("+", "-")) or line.startswith(("+++ ", "--- ")):
            continue
        text = line[1:].strip()
        if text and not text.startswith(("//", "/*", "*")):
            (added if line[0] == "+" else removed).append(text)
    after, before = "\n".join(added), "\n".join(removed)
    signals = review(diff)
    words = [set(re.findall(r"[A-Za-z_]\w*", s)) for s in (before, after)]
    left, right = words
    shape = [
        1.0,
        not added,
        not removed,
        len(added) > len(removed),
        len(added) < len(removed),
        len(added) == len(removed) == 1,
        min(len(added) + len(removed), 10) / 10,
        len(left & right) / max(1, len(left | right)),
        bool(right - left),
        bool(left - right),
        before in after and bool(before),
    ]
    for pattern in (
        r"\breturn\b",
        r"\bthrow\b",
        r"\bif\b",
        r"\bnull\b",
        r"\b(?:true|false)\b",
        r"\b\d+\b",
        r"&&|\|\|",
        r"!=|==|<=|>=",
        r"\b\w+\(",
        r'"[^"]*"',
    ):
        delta = len(re.findall(pattern, after)) - len(re.findall(pattern, before))
        shape.extend([delta < 0, delta > 0])
    shape.extend(
        key in signals
        for key in ("deletion_only", "lost_branch", "literal_return", "extra_condition")
    )
    return tuple(float(x) for x in shape)


def score(weights, vector):
    return sum(w * x for w, x in zip(weights, vector, strict=True))


def fit(training):
    """Fixed-step L2 regularized logistic ranking. No holdout threshold tuning."""
    weights = [0.0] * len(training[0][0])
    for _ in range(120):
        grad = [0.0] * len(weights)
        for vector, label in training:
            residual = label - 1 / (1 + math.exp(-score(weights, vector)))
            for j, value in enumerate(vector):
                grad[j] += residual * value
        for j, value in enumerate(grad):
            weights[j] += 0.4 * (value / len(training) - (0.01 * weights[j] if j else 0))
    return weights


def dataset(root):
    tip = subprocess.check_output(["git", "-C", root, "rev-parse", "HEAD"], text=True).strip()
    if tip != PIN:
        raise ValueError("use pinned DRR checkout")
    patches, groups, labels = {}, defaultdict(set), defaultdict(set)
    with (root / "statistics/patches_overview.csv").open() as f:
        for entry in csv.DictReader(f):
            p = (root / "Patches" / entry["url_link"].split("/Patches/")[1]).resolve()
            if not p.is_relative_to((root / "Patches").resolve()):
                raise ValueError("unexpected path")
            raw = p.read_bytes()
            key = hashlib.sha256(raw).hexdigest()
            patches[key] = raw.decode()
            groups[key].add(re.sub(r"[0-9]", "", entry["bug_id"]))
            labels[key].add(entry["dataset"])
    rows = []
    for key, text in sorted(patches.items()):
        if len(groups[key]) == len(labels[key]) == 1:
            rows.append(
                (
                    next(iter(groups[key])),
                    key,
                    features(text),
                    bool(review(text)),
                    "Doverfitting" in labels[key],
                )
            )
    return rows


def compare(rows):
    if len({r[1] for r in rows}) != len(rows):
        raise ValueError("duplicate patch")
    if len({r[0] for r in rows}) < 2:
        raise ValueError("need separate training and evaluation projects")
    report = {}
    for group in sorted({r[0] for r in rows}):
        train = [(r[2], r[4]) for r in rows if r[0] != group]
        test = [r for r in rows if r[0] == group]
        weights = fit(train)
        # Exact patch digest breaks ties. Report both extremes as a sensitivity check.
        ranked = sorted(test, key=lambda r: (-score(weights, r[2]), r[1]))
        baseline = [r for r in test if r[3]]
        budget = len(baseline)
        low = high = 0
        if budget:
            boundary = score(weights, ranked[budget - 1][2])
            above = [r for r in ranked if score(weights, r[2]) > boundary]
            tied = [r for r in ranked if score(weights, r[2]) == boundary]
            slots = budget - len(above)
            hits = sum(r[4] for r in above)
            positive = sum(r[4] for r in tied)
            low = hits + max(0, slots - (len(tied) - positive))
            high = hits + min(slots, positive)
        report[group] = dict(
            tie_low=low,
            tie_high=high,
            samples=len(test),
            actual=sum(r[4] for r in test),
            alerts=budget,
            baseline=sum(r[4] for r in baseline),
            ranked=sum(r[4] for r in ranked[:budget]),
        )
    report["total"] = {k: sum(r[k] for r in report.values()) for k in next(iter(report.values()))}
    return report


if __name__ == "__main__":
    print(json.dumps(compare(dataset(Path(sys.argv[1]))), indent=2))
