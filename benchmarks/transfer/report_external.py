"""Keep the full denominator, report repeat assertions and failed calibration."""
import json
from pathlib import Path

rows = [json.loads(s) for s in Path("scored.jsonl").read_text().splitlines()]
assert len(rows) == len({r["task_id"] for r in rows}) == 164
frozen = json.loads(Path("frozen.json").read_text())
for result, ranking in zip(rows, frozen, strict=True):
    assert result["task_id"] == ranking["task_id"]
    result["scores"] = ranking.get("scores", [])
    print("TRANSFER", json.dumps(result))
for label, population in [
    ("all", rows),
    ("new_assertions", [r for r in rows if r["extra_assertions"]]),
    ("disjoint_assertions", [r for r in rows if not r["shared_assertions"]]),
]:
    print("TOTALS", label, len(population), {
        k: sum(bool(r[k]) for r in population)
        for k in ("first_pass", "model_pass", "first", "reference", "parent")
    })
Path("external.json").write_text(json.dumps(rows, indent=2) + "\n")
