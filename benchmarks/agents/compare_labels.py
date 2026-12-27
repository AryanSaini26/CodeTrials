"""Compare published submissions offline, verifying every column against its source."""

import argparse
import csv
import hashlib
import json
from itertools import combinations
from pathlib import Path

from codetrials.paired_review import ManifestEntry, Record, compare

HERE = Path(__file__).resolve().parent
# SHA-256 of evaluation/verified/<submission>/results/results.json in
# SWE-bench/experiments at 40f164d5b8f1d249bf95a6df8b74b577fd8e519d.
SHA256 = {
    "20241208_gru": "8b9da5e09b77b635c8698c394e2bbc06d9b031ba89cf79700f8f96fc23ed92f2",
    "20250415_openhands": "69e597d2147e519116a870fd482bb06254954894f356618cfdef645b516711d3",
    "20250612_trae": "b9b67280f5825ba901d454d9ef6a7a79874a1637baca935c1445d2c0d47ea605",
    "20250623_warp": "406eac700b76585714ba60c771162ad94ad48d7fc98201e7e5a46889de921422",
    "20250710_bloop": "26ba9857ba26e2daf2f3ec60727ef4d892c566f246e28ef342950277504aec97",
}
STATUS = {"A": "absent", "I": "incomplete", "P": "passed", "U": "failed"}
SUITE = "SWE-bench_Verified"


def read_labels(path):
    with path.open(newline="") as source:
        reader = csv.reader(source)
        if next(reader, None) != ["issue", *SHA256]:
            raise ValueError("Unexpected columns")
        runs = {agent: [] for agent in SHA256}
        for issue, *cells in reader:
            for agent, cell in zip(SHA256, cells, strict=True):
                runs[agent].append(Record(case=issue, suite=SUITE, status=STATUS[cell]))

    for agent, rows in runs.items():
        # The five published files use sorted arrays, two-space indentation and no final LF.
        archive = {
            label: sorted(row.case for row in rows if row.status == status)
            for label, status in [
                ("no_generation", "absent"),
                ("no_logs", "incomplete"),
                ("resolved", "passed"),
            ]
        }
        digest = hashlib.sha256(json.dumps(archive, indent=2).encode()).hexdigest()
        if digest != SHA256[agent]:
            raise ValueError(f"Cannot reproduce upstream results for {agent}")
    return runs


def reports():
    data = json.loads((HERE.parent / "transfer/repository-results.json").read_text())
    tasks = [
        ManifestEntry(
            case=row["instance"],
            suite=SUITE,
            repository=row["instance"].rsplit("-", 1)[0].replace("__", "/"),
        )
        for row in data["rows"]
    ]
    if len(tasks) != 500:
        raise ValueError("Expected the full Verified split")
    runs = read_labels(HERE / "labels.csv")
    for left, right in combinations(runs, 2):
        yield {
            "baseline": left,
            "candidate": right,
            **compare(runs[left], runs[right], manifest=tasks),
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="Include case IDs and transitions")
    args = parser.parse_args()
    rows = list(reports())
    if args.json:
        print(json.dumps(rows, indent=2))
        return
    print(
        "| Earlier | Later | Gains | Losses | Net | Both scored | Net on both "
        "| Task Δ (pp) | Repo Δ (pp) | Repos down |"
    )
    print("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for row in rows:
        observed = len(row["observed_gains"]) - len(row["observed_regressions"])
        print(
            f"| {row['baseline']} | {row['candidate']} | {len(row['gained_pass'])} "
            f"| {len(row['lost_pass'])} | {row['net']:+} "
            f"| {row['jointly_scored']} | {observed:+} | {row['task_weighted_change_pp']:+.2f} "
            f"| {row['repository_weighted_change_pp']:+.2f} | {len(row['repository_losses'])} |"
        )


if __name__ == "__main__":
    main()
