"""Paired Stratum experiment. Treat external repositories strictly as data."""

import csv
import hashlib
import json
import sqlite3
import subprocess
import sys
from contextlib import closing
from multiprocessing import Pool
from pathlib import Path
from time import perf_counter_ns

from context_eval import controls, intersects, targets
from context_pack import encode, pack
from edits import candidates
from issue_search import rankings
from syntax_windows import adaptive
from workspace_search import build, snapshot


def propose(source, rows, prompt):
    # The fixed syntax agent can only propose changes on lines in the packet.
    # It uses the enclosing source as a parse tree, never as an editable window.
    for row in rows:
        path = row["path"]
        shown = list(enumerate(row["lines"], row["start"]))
        try:
            edits = candidates(source[path], shown, prompt, 1)
        except (SyntaxError, ValueError, RecursionError, OverflowError):
            continue
        if edits:
            return path, edits[0]
    return None


def measure(path):
    task = json.loads(path.read_text())
    repo = Path(sys.argv[2]) / task["repo"].split("/")[1]
    base, query = task["base"], task["query"]
    raw = dict(snapshot(repo, base))
    source = {p: b.decode(errors="replace") for p, b in raw.items()}
    with closing(sqlite3.connect(":memory:")) as db:
        build(db, base, raw.items())
        ranks = rankings(db, base, query)
    ranks["rg"] = controls(query, source)[0]
    ranks["adaptive"] = ranks["fused"]
    results = []
    for mode in ("rg", "bm25", "fused", "adaptive"):
        started = perf_counter_ns()
        paths = ranks[mode][: 5 if mode == "adaptive" else 1]
        extract = adaptive if mode == "adaptive" else pack
        rows = extract(query, [(p, source[p]) for p in paths], 8192)
        edit = propose(source, rows, query)
        elapsed = (perf_counter_ns() - started) // 1000
        results.append((mode, rows, edit, elapsed))

    # Access the reference only after all four attempts have been frozen.
    diff = subprocess.check_output(
        ["git", "diff", "--no-ext-diff", "--no-textconv", base, task["sha"]], cwd=repo
    ).decode(errors="replace")
    target, _, _ = targets(diff, source)
    records = []
    for mode, rows, edit, elapsed in results:
        exact = False
        if edit:
            p, change = edit
            updated = source[p].split("\n")
            updated[change.line - 1] = change.after
            if (p, change.line) in target:
                expected = (
                    subprocess.check_output(
                        ["git", "show", task["sha"] + ":" + p], cwd=repo, stderr=subprocess.DEVNULL
                    )
                    if subprocess.run(
                        ["git", "cat-file", "-e", task["sha"] + ":" + p],
                        cwd=repo,
                        stderr=subprocess.DEVNULL,
                    ).returncode
                    == 0
                    else None
                )
                exact = "\n".join(updated).encode() == expected
        records.append(
            dict(
                repo=task["repo"],
                issue=task["issue"],
                fix=task["sha"],
                base=base,
                query_sha256=hashlib.sha256(query.encode()).hexdigest(),
                mode=mode,
                eligible=int(bool(target)),
                visible=int(intersects(rows, target)),
                bytes=len(encode(rows)),
                proposed=int(bool(edit)),
                on_line=int(bool(edit and (edit[0], edit[1].line) in target)),
                exact_file=int(exact),
                pack_propose_us=elapsed,
            )
        )
    return records


if __name__ == "__main__":
    with (
        Pool(processes=3, maxtasksperchild=5) as workers,
        Path(sys.argv[3]).open("w") as f,
    ):
        out = None
        for records in workers.imap(measure, sorted(Path(sys.argv[1]).glob("*.json"))):
            if out is None:
                out = csv.DictWriter(f, fieldnames=list(records[0]), lineterminator="\n")
                out.writeheader()
            out.writerows(records)
            f.flush()
