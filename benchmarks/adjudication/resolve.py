"""Test the four label disagreements and the unreadable output on fresh runners."""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "official"))
from evaluate import archive, dataset, evaluate  # noqa: E402

audit = json.loads((HERE / "audit.json").read_text())
cases = [r for r in audit["rows"] if r["status"] == "unparsed" or (
    r["status"] in ("resolved", "unresolved") and (r["status"] == "resolved") != r["published"]
)]
if len(cases) != 5:
    raise ValueError("Unexpected discrepancy set")
case = cases[int(sys.argv[1])]
issue = case["issue"]
agent = audit["agent"]
tasks, revision = dataset()
if revision != audit["revision"] or agent != "20250415_openhands":
    raise ValueError("Re-grade and replay must use identical revisions")
print("AUDIT", issue, case["status"], case["published"])
# Give both sides the same five-minute budget on these diagnostic reruns.
patch = archive.patch(agent, issue).decode()
evaluate(tasks[issue], revision, [(agent, patch)], timeout=300)
