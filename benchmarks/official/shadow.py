"""Check parser agreement with archived labels, separate from CI review decisions."""

import json
from pathlib import Path

from codetrials.advisory import Observation, summarize

raw = json.loads(Path("benchmarks/adjudication/audit.json").read_text())
statuses = {"resolved": "pass", "unresolved": "flag", "unparsed": "unknown", "absent": "unknown"}
rows = [
    Observation(
        case=r["issue"],
        verdict=statuses[r["status"]],
        regression=not r["published"] if type(r.get("published")) is bool else None,
    )
    for r in raw["rows"]
]
counts = summarize(rows)
print(json.dumps(counts, indent=2))
assert counts["total"] == 500 and counts["scored"] == 498
assert counts["false_flags"] == 0 and counts["misses"] == 4
assert counts["inconclusive"] == 2 and counts["decisions_recorded"] == 0
