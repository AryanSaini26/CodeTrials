"""Run official Verified scripts and grading in disposable, network-isolated containers."""

import argparse
import csv
import json
import os
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "agents"))
import archive  # noqa: E402


def controls():
    with (HERE / "controls.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    keys = {(r["issue"], r["agent"]) for r in rows}
    expected = {(i, a) for i in archive.REPLAY for a in archive.AGENTS}
    if keys != expected or len(rows) != len(keys):
        raise ValueError("Expected all 50 unique comparisons")
    return rows


def dataset():
    import pyarrow.parquet as pq

    url = "https://huggingface.co/datasets/SWE-bench/SWE-bench_Verified/"
    ref = "78f471bf655a3137b2e8a75af1501690ec009ec3"
    api = url.replace("/datasets/", "/api/datasets/") + "revision/" + ref
    info = json.loads(archive.fetch(api))
    rev = info["sha"]
    if rev != ref:
        raise ValueError("Unexpected dataset revision")
    file = next(x["rfilename"] for x in info["siblings"]
                if "test" in x["rfilename"] and x["rfilename"].endswith(".parquet"))
    raw = archive.fetch(url + "resolve/" + rev + "/" + file)
    with tempfile.TemporaryDirectory() as temp:
        src = Path(temp) / "test.parquet"
        src.write_bytes(raw)
        rows = pq.read_table(src).to_pylist()
    if "eval_script" in rows[0]:
        if len(rows) != 500 or sorted(r["instance_id"] for r in rows) != archive.IDS:
            raise ValueError("Verified split changed")
        print("VERIFIED_DATASET", rev, archive.digest(raw), flush=True)
        return {r["instance_id"]: r for r in rows}, rev
    raise ValueError("Missing official v5 scripts")


def runner(row, predictions, name):
    from docker.models.containers import ContainerCollection
    from swebench.harness import run_evaluation as harness

    create = ContainerCollection.create

    def restricted(self, *args, **kwargs):
        kwargs.update(network_disabled=True, cap_add=[], pids_limit=512,
                      mem_limit="5g", security_opt=["no-new-privileges"])
        return create(self, *args, **kwargs)

    issue = row["instance_id"]
    Path("task.json").write_text(json.dumps([row]))
    Path("candidate.json").write_text(json.dumps([{
        "instance_id": issue, "model_name_or_path": name, "model_patch": predictions,
    }]))
    with patch.object(ContainerCollection, "create", restricted):
        harness.main(dataset_name="task.json", split="test", instance_ids=[issue],
                     predictions_path="candidate.json", max_workers=1, open_file_limit=4096,
                     run_id=name, timeout=1200, rewrite_reports=False, modal=False)
    directory = harness.RUN_EVALUATION_LOG_DIR / name / name / issue
    path = directory / harness.LOG_REPORT
    data = {"issue": issue, "agent": name, "patch": archive.digest(predictions.encode())}
    if not path.exists():
        if harness.APPLY_PATCH_FAIL in (directory / harness.LOG_INSTANCE).read_text():
            return dict(data, verdict="apply")
        raise RuntimeError(f"Missing official report for {issue} {name}")
    report = json.loads(path.read_text())[issue]
    if report.get("infra_failure") or not report.get("tests_status"):
        raise RuntimeError(f"No test result for {issue} {name}")
    for key in ("FAIL_TO_PASS", "PASS_TO_PASS"):
        status = report["tests_status"][key]
        data[key] = [len(status["success"]), len(status["failure"])]
    return dict(data, verdict="resolved" if report["resolved"] else "unresolved")


def evaluate(task, revision, candidates):
    issue = task["instance_id"]
    image = task["image"]
    subprocess.run(["docker", "pull", image], check=True)
    image_id = subprocess.check_output(
        ["docker", "image", "inspect", image, "--format", "{{.Id}}"], text=True
    ).strip()
    reports = []
    for name, change in [("reference", task["patch"]), *candidates]:
        with tempfile.TemporaryDirectory() as work:
            before = Path.cwd()
            try:
                os.chdir(work)
                report = runner(task, change, name)
            finally:
                os.chdir(before)
        if name == "reference" and report["verdict"] != "resolved":
            raise RuntimeError("Gold reference failed")
        report.update(image=image, image_id=image_id, dataset=revision, base=task["base_commit"])
        reports.append(report)
        print("OFFICIAL", json.dumps(report), flush=True)
    Path(f"official-{issue}.json").write_text(json.dumps(reports, indent=2))


def score():
    reports = [r for f in Path().glob("official-*.json") for r in json.loads(f.read_text())]
    index = {(r["issue"], r["agent"]): r for r in reports}
    if len(index) != len(reports) or len(index) != 60 or len({r["dataset"] for r in reports}) != 1:
        raise ValueError("Duplicate, incomplete or mixed-revision evaluation")
    counts = Counter()
    for old in controls():
        issue = old["issue"]
        ref = index[issue, "reference"]
        r = index[issue, old["agent"]]
        if ref["verdict"] != "resolved" or ref["image_id"] != r["image_id"]:
            raise ValueError("Invalid control")
        if r["patch"] != old["patch_sha256"]:
            raise ValueError("Unrecognized patch")
        counts[r["verdict"]] += 1
        r["targeted"] = old["attempt1"]
        r["published"] = old["published_resolved"] == "1"
        if r["verdict"] != "apply":
            counts["scored"] += 1
            counts["agreement"] += int((r["verdict"] == "resolved") == r["published"])
        if r["targeted"] == "apply":
            counts["previous_conflicts_now_scored"] += int(r["verdict"] != "apply")
    print("RESULT", dict(counts))
    Path("comparison.json").write_text(json.dumps({"counts": counts, "runs": reports}, indent=2))


def full_report():
    rows = []
    for key in archive.IDS:
        control, candidate = json.loads(Path(f"official-{key}.json").read_text())
        if (control["agent"] != "reference" or control["verdict"] != "resolved"
                or candidate["agent"] != "candidate" or candidate["issue"] != key
                or control["issue"] != key or control["image_id"] != candidate["image_id"]
                or control["dataset"] != candidate["dataset"]):
            raise ValueError(f"Invalid reference or submission for {key}")
        rows.append(candidate)
    if len({r["dataset"] for r in rows}) != 1:
        raise ValueError("Mixed revisions")
    counts = Counter(r["verdict"] for r in rows)
    print("FULL", dict(counts), "resolved fraction", counts["resolved"] / 500)
    Path("verified.json").write_text(json.dumps({"counts": counts, "runs": rows}, indent=2))


def main():
    parser = argparse.ArgumentParser()
    options = parser.add_mutually_exclusive_group(required=True)
    options.add_argument("--lane", type=int, choices=range(10))
    options.add_argument("--full-report", action="store_true")
    options.add_argument("--score", action="store_true")
    options.add_argument("--predictions", type=Path)
    parser.add_argument("--shards", type=int, default=1)
    parser.add_argument("--shard", type=int, default=0)
    args = parser.parse_args()
    if args.full_report:
        full_report()
        return
    if args.score:
        score()
        return
    tasks, revision = dataset()
    if args.lane is not None:
        issue = archive.REPLAY[args.lane]
        candidates = []
        for c in controls():
            if c["issue"] == issue:
                raw = archive.patch(c["agent"], issue)
                if archive.digest(raw) != c["patch_sha256"]:
                    raise ValueError("Archive drift")
                candidates.append((c["agent"], raw.decode()))
        evaluate(tasks[issue], revision, candidates)
        return
    if not 0 <= args.shard < args.shards <= 500:
        parser.error("Use zero-based shards between 0 and shards - 1")
    entries = [json.loads(line) for line in args.predictions.read_text().splitlines()]
    if sorted(r["instance_id"] for r in entries) != archive.IDS:
        parser.error("Provide one JSONL prediction for every Verified task")
    for r in sorted(entries, key=lambda r: r["instance_id"])[args.shard::args.shards]:
        task = tasks[r["instance_id"]]
        change = r["model_patch"]
        if not isinstance(change, str) or not change.strip():
            parser.error("A full submission requires a nonempty patch for each instance")
        evaluate(task, revision, [("candidate", change)])


if __name__ == "__main__":
    main()
