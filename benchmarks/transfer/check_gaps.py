"""Validate identities and account for every case without running candidate code."""

import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).parent


def read(file):
    return json.loads((ROOT / file).read_text())["rows"]


def main():
    runs = read("gap-results.json")
    prior = {r["task_id"]: r for r in read("expanded-audit.json") if r.get("model") == "incomplete"}
    frozen = {r["task_id"]: r["model"] for r in read("expanded-results.json")}
    assert len(runs) == len(prior) == 12
    counts = Counter()
    for result in runs:
        key = "Python/" + str(result["task"])
        previous = prior.pop(key)
        assert frozen[key] == result["selected"]
        row = result["counts"]
        assert all(type(v) is int and v >= 0 for v in row.values())
        assert row["already_agreed"] == previous["compared"]
        assert sum(v for k, v in row.items() if k.startswith("extra_")) == previous["uncalibrated"]
        counts.update(row)
    assert not prior
    assert counts["extra_match"] == 45 and counts["extra_mismatch"] == 229
    assert counts["extra_timeout"] == 19
    assert sum(v for k, v in counts.items() if k.startswith("extra_abstain")) == 182
    assert counts["new_match"] == 3057 and counts["new_mismatch"] == 13
    total = sum(v for k, v in counts.items() if k.startswith("extra_"))
    assert total == 475
    assert f"on {total} inputs" in (ROOT / "gaps.md").read_text()
    print(f"12 frozen hashes, {total} gaps and 3,070 extra checks reconciled")


if __name__ == "__main__":
    main()
