"""Replay advisory checks on consecutive merged PRs. No checkout or patch execution."""

import argparse
import json
import re
import statistics
import time
from pathlib import Path

from change_scope import git, inventory, resolve, review
from verify_scope import expected, tree

from codetrials.triage import review as triage

PIN = "d56540ff678473ef990c5ad4a73f88ad07253a14"


def measure(root, base, head):
    start = time.perf_counter_ns()
    paths = inventory(root, base, head)
    matched = review(paths)
    java = [p for p in paths if p.startswith("src/main/java/") and p.endswith(".java")]
    verdict = "unavailable"
    reasons = []
    if java:
        raw = git(
            root,
            "diff",
            "--no-ext-diff",
            "--no-textconv",
            "--no-renames",
            base,
            head,
            "--",
            ":(top,glob)src/main/java/**/*.java",
        )
        try:
            reasons = triage(raw.decode())
        except ValueError:
            verdict = "unknown"
        else:
            verdict = "inspect" if reasons else "normal"
    elapsed = time.perf_counter_ns() - start
    # This tree comparison is a check on path matching only, never a bug label.
    left, right = tree(root, base), tree(root, head)
    changed = sorted(p for p in left.keys() | right.keys() if left.get(p) != right.get(p))
    truth = [p for p in changed if expected(p)]
    if paths != changed:
        raise ValueError(f"diff and tree disagree at {head}")
    return dict(
        paths=len(paths),
        protected=len(matched),
        java_files=len(java),
        extras=len(set(matched) - set(truth)),
        misses=len(set(truth) - set(matched)),
        signals=reasons,
        verdict=verdict,
    ), elapsed


def replay(root, tip, limit, *, java_only=False):
    if not 1 <= limit <= 1000:
        raise ValueError("choose a sample of 1..1000 merges")
    ref = resolve(root, tip)
    merges = git(root, "log", "--first-parent", "--merges", "--format=%H %P%x09%s", ref)
    rows = []
    seen = set()
    for entry in merges.decode(errors="replace").splitlines():
        ids, title = entry.split("\t", 1)
        match = re.match(r"Merge pull request #(\d+)\b", title)
        if not match:
            continue
        pr = int(match[1])
        if pr in seen:
            raise ValueError("repeated PR in first-parent sample")
        seen.add(pr)
        head, base, *_ = ids.split()
        if java_only and not any(
            p.startswith("src/main/java/") and p.endswith(".java")
            for p in inventory(root, base, head)
        ):
            continue
        repeat = [measure(root, base, head) for _ in range(3)]
        result = repeat[0][0]
        if any(data != result for data, _ in repeat):
            raise RuntimeError(f"unstable verdict on PR {pr}")
        rows.append(
            dict(
                pr=pr,
                head=head,
                base=base,
                **result,
                median_us=statistics.median(t for _, t in repeat) // 1000,
            )
        )
        if len(rows) == limit:
            return rows
    raise ValueError("not enough PR merge commits, fetch more history")


def summary(rows):
    if not rows or len({r["pr"] for r in rows}) != len(rows):
        raise ValueError("empty or duplicate records")
    times = sorted(r["median_us"] for r in rows)
    return {
        "prs": len(rows),
        "changed": sum(r["paths"] for r in rows),
        "protected": sum(r["protected"] for r in rows),
        "extras": sum(r["extras"] for r in rows),
        "misses": sum(r["misses"] for r in rows),
        "production_java": sum(bool(r["java_files"]) for r in rows),
        "inspect": sum(r["verdict"] == "inspect" for r in rows),
        "unknown": sum(r["verdict"] == "unknown" for r in rows),
        "median_us": statistics.median(times),
        "p95_us": times[(95 * len(times) - 1) // 100],
        "bug_labels": None,
        "review_decisions": None,
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("repository", type=Path)
    cli.add_argument("--tip", default=PIN)
    cli.add_argument("--count", type=int, default=20)
    cli.add_argument("--java-only", action="store_true")
    cli.add_argument("--output", type=Path)
    args = cli.parse_args()
    rows = replay(args.repository, args.tip, args.count, java_only=args.java_only)
    print(json.dumps(summary(rows), indent=2))
    if args.output:
        args.output.write_text(json.dumps(rows, indent=2) + "\n")
