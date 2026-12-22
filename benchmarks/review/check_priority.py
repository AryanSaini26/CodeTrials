"""Exercise split integrity, tie handling and archived PR evidence."""

import itertools
import json
import sys
import tempfile
from pathlib import Path

from heldout_priority import compare, features
from prioritize import prioritize

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from replay_merges import summary

root = Path(__file__).parent
a = features("--- a/F.java\n+++ b/F.java\n- return fn();\n+ return false;")
b = features("--- a/Z.java\n+++ b/Z.java\n- return fn();\n+ return false;")
assert a == b
data = [("A", "a", a, True, False), ("A", "b", b, False, True), ("B", "c", a, False, True)]
result = compare(data)
assert result["A"]["tie_low"] == 0 and result["A"]["tie_high"] == 1
assert result["B"]["ranked"] == 0
for invalid in ([], data[:2], [*data, data[1]]):
    try:
        compare(invalid)
    except ValueError:
        continue
    raise AssertionError("invalid split accepted")
with tempfile.TemporaryDirectory() as folder:
    p = Path(folder) / "input.patch"
    p.write_text("- return foo();\n+ return true;")
    assert len(prioritize([0] * len(a), [p])) == 1
    for content, copies in [("x", 1), ("+" * 2_000_001, 1), ("+int x;", 2)]:
        p.write_text(content)
        try:
            prioritize([0] * len(a), [p] * copies)
        except ValueError:
            continue
        raise AssertionError("bad candidate accepted")
out = json.loads((root / "heldout.json").read_text())
total = out.pop("total")
assert all(sum(r[k] for r in out.values()) == v for k, v in total.items())
assert total["samples"] == 571 and total["alerts"] == 145
for r in out.values():
    assert 0 <= r["tie_low"] <= r["ranked"] <= r["tie_high"] <= r["alerts"]
for filename in ["merges.json", "java_merges.json"]:
    rows = json.loads((root / filename).read_text())
    report = summary(rows)
    assert report["prs"] == 20 and report["extras"] == report["misses"] == 0
    assert report["bug_labels"] is report["review_decisions"] is None
    if filename.startswith("java_"):
        assert report["production_java"] == 20
    else:
        assert all(a["base"] == b["head"] for a, b in itertools.pairwise(rows))
print(total)
