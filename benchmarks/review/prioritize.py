"""Rank local Java repair candidates, without sending, applying or executing diffs."""

import argparse
import hashlib
import json
from pathlib import Path

from heldout_priority import dataset, features, fit, score


def prioritize(weights, files):
    rows = []
    seen = set()
    for path in files:
        with path.open("rb") as f:
            data = f.read(2_000_001)
        if len(data) > 2_000_000:
            raise ValueError(f"oversized patch: {path}")
        digest = hashlib.sha256(data).hexdigest()
        if digest in seen:
            raise ValueError("duplicate patch")
        seen.add(digest)
        value = score(weights, features(data.decode()))
        rows.append(dict(file=str(path), digest=digest, margin=value))
    return sorted(rows, key=lambda r: (-r["margin"], r["digest"]))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("dataset", type=Path, help="pinned DRR checkout")
    cli.add_argument("patches", type=Path, nargs="+")
    cli.add_argument("--limit", type=int, required=True)
    args = cli.parse_args()
    if not 1 <= args.limit <= len(args.patches):
        cli.error("review limit must be between 1 and the patch count")
    train = dataset(args.dataset)
    weights = fit([(r[2], r[4]) for r in train])
    ranked = prioritize(weights, args.patches)
    print(
        json.dumps(dict(inspect=ranked[: args.limit], deferred=len(ranked) - args.limit), indent=2)
    )
