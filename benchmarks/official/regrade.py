"""Re-grade public test output with the pinned parser. Never execute archived logs."""

import gzip
import io
import json
import subprocess
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from evaluate import archive, dataset
from swebench.harness.grading import get_eval_report
from swebench.harness.utils import make_test_spec

AGENT = "20250415_openhands"


def audit(task):
    key = task["instance_id"]
    prefix = archive.BUCKET + AGENT + "/logs/" + key + "/"
    row = {"issue": key}
    for filename in ("test_output.txt", "test_output.txt.gz"):
        try:
            raw = subprocess.check_output([
                "curl", "-fsL", "--retry", "3", "--max-filesize", "20000000",
                "--max-time", "50", prefix + filename,
            ])
        except subprocess.CalledProcessError:
            continue
        if raw.startswith(b"\x1f\x8b"):
            with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:
                raw = stream.read(20000001)
        if len(raw) > 20000000:
            raise ValueError("Oversized log")
        row["sha256"] = archive.digest(raw)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "test_output.txt"
            path.write_text(raw.decode(errors="replace"))
            # The upstream parser needs a non-null patch marker for logs-only grading.
            pred = dict(instance_id=key, model_name_or_path=AGENT, model_patch="archived")
            result = get_eval_report(make_test_spec(task), pred, path, True)[key]
        if not result.get("tests_status"):
            return dict(row, status="unparsed")
        return dict(row, status="resolved" if result["resolved"] else "unresolved")
    return dict(row, status="unavailable")


def main():
    tasks, revision = dataset()
    labels = archive.outcomes(AGENT)
    absent = set(labels["no_generation"] + labels["no_logs"])
    selected = [tasks[key] for key in archive.IDS if key not in absent]
    if not any("sha256" in audit(row) for row in selected[:3]):
        raise RuntimeError("Check the public archive before batch retrieval")
    with ThreadPoolExecutor(max_workers=5) as pool:
        rows = list(pool.map(audit, selected))
    rows.extend({"issue": key, "status": "absent"} for key in sorted(absent))
    if sorted(row["issue"] for row in rows) != archive.IDS:
        raise ValueError("Incomplete ID set")
    counts = Counter()
    for row in rows:
        row["published"] = row["issue"] in labels["resolved"]
        counts[row["status"]] += 1
        if row["status"] in ("resolved", "unresolved"):
            counts["scored"] += 1
            counts["agreement"] += int((row["status"] == "resolved") == row["published"])
    print("ARCHIVE", dict(counts))
    audit_data = dict(agent=AGENT, revision=revision, counts=counts, rows=rows)
    Path("audit.json").write_text(json.dumps(audit_data, indent=2))
    if counts["scored"] < 400:
        raise RuntimeError("Insufficient parsable coverage")


if __name__ == "__main__":
    main()
