"""Verify denominators and recompute outcomes without network, untrusted code or a model."""
import json
import math
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent


def read(name):
    rows = json.loads((HERE / name).read_text())["rows"]
    by_id = {item["task_id"]: item for item in rows}
    assert len(by_id) == len(rows)
    return by_id


def validate(name):
    rows = read(name + "-results.json")
    audit = read(name + "-audit.json")
    assert set(rows) == {f"Python/{i}" for i in range(164)}
    assert set(audit) == {key for key, r in rows.items() if r["first_pass"] or r["model_pass"]}
    for key, r in rows.items():
        assert r["parent"] is False and r["reference"] is True
        choices = r["choices"]
        assert len(choices) <= 6
        assert (r["status"] == "proposed") == bool(choices)
        assert 0 <= r["tested"] <= (400 if r.get("expanded") else 200)
        assert all(math.isfinite(x) for x in r["scores"])
        assert len(r["scores"]) == (len(choices) if len(choices) > 1 else 0)
        selected = set()
        for mode in ("first", "model"):
            best = 0
            if mode == "model" and r["scores"]:
                best = r["scores"].index(max(r["scores"]))
            assert r[mode] == (choices[best]["sha"] if choices else None)
            passed = bool(choices and choices[best]["green"] and r["visible_reference"])
            assert r[mode + "_pass"] is passed
            if not passed:
                assert mode not in audit.get(key, {})
                continue
            selected.add(r[mode])
            a = audit[key]
            assert 0 <= a["compared"] <= a["total"] == a["compared"] + a["uncalibrated"]
            assert 0 <= a["ref_timeouts"] <= a["uncalibrated"]
            patch = a["patches"][r[mode]]
            assert 0 <= patch["timeouts"] <= patch["errors"]
            assert 0 <= patch["errors"] <= patch["mismatches"] <= a["compared"]
            verdict = "failed" if patch["mismatches"] else (
                "incomplete" if a["uncalibrated"] or not a["total"] else "passed"
            )
            assert a[mode] == verdict
        if selected:
            assert selected == set(audit[key]["patches"])
    print(name, len(rows), Counter(r["status"] for r in rows.values()))
    for mode in ("first", "model"):
        tested = [r for r in audit.values() if mode in r]
        print(mode, len(tested), Counter(r[mode] for r in tested),
              "comparisons", sum(r["compared"] for r in tested))
    return rows


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    original, expanded = validate("external"), validate("expanded")
    for key, before in original.items():
        after = expanded[key]
        assert after["expanded"] == (before["status"] == "no_candidate")
        if not after["expanded"]:
            for field in ("first", "model", "first_pass", "model_pass"):
                assert before[field] == after[field]
