"""Replay the published path-policy decisions without pulling source or importing pyarrow."""

import hashlib
import json
from collections import Counter
from pathlib import Path

from repository import DATA, FROZEN, REPOS, blocked


def main():
    root = Path(__file__).parent
    doc = json.loads((root / "repository-results.json").read_text())
    assert doc["dataset"] == DATA
    assert (
        FROZEN
        == doc["editor"]
        == hashlib.sha256(
            b"".join((root / name).read_bytes() for name in ("search.py", "expand_external.py"))
        ).hexdigest()
    )
    rows = doc["rows"]
    assert len(rows) == len({r["instance"] for r in rows}) == 500
    assert len({r["instance"].rsplit("-", 1)[0] for r in rows}) == 12
    assert Counter(r["status"] for r in rows) == {
        "hit": 2,
        "miss": 24,
        "outside_function": 3,
        "shape": 152,
        "guard_only": 319,
    }
    for r in rows:
        first = r["instance"].rsplit("-", 1)[0].replace("__", "/") in REPOS
        assert first == (r["status"] != "guard_only")
        assert r["source"] and r["tests"] and set(r["tests"]) - set(r["source"])
        names = sorted(set(r["source"] + r["tests"]))
        assert blocked(r["source"]) is r["original"] is False
        assert blocked(r["source"], revised=True) is r["revised_original"] is False
        assert blocked(names) is r["combined"] is (r["instance"] != "pytest-dev__pytest-5631")
        assert blocked(names, revised=True) is r["revised_combined"] is True
    # A fixture can be a production module. Keep this false positive visible.
    assert blocked(["lib/testing/adapter.py"], revised=True)
    assert not blocked(["lib/testing_adapter.py"], revised=True)
    print("Verified both path policies on 500 pairs, including the original miss.")


if __name__ == "__main__":
    main()
