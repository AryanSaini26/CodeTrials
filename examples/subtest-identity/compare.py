"""Read the emitted reports unchanged. Model alternate names separately."""

import re
import sys
from collections import Counter
from pathlib import Path

from codetrials.junit_review import read_report


def keys(case, mode):
    report = read_report(Path(sys.argv[1]) / (case + ".xml"))
    assert set(report.values()) == {"passed"}
    counts = Counter()
    identities = []
    for classname, name in report:
        label = re.sub(r" \[subtest \d+\] ", " ", name)
        counts[classname, label] += 1
        if mode == "actual":
            identities.append((classname, name))
        elif mode == "description":
            identities.append((classname, label))
        else:
            identities.append((classname, label, counts[classname, label]))
    return identities


for scheme in ("actual", "description", "occurrence"):
    original = set(keys("original", scheme))
    assert len(original) == 3
    for scenario in ("front", "back", "swap", "repeat"):
        rows = keys(scenario, scheme)
        current = set(rows)
        print(
            scheme,
            scenario,
            "removed",
            len(original - current),
            "added",
            len(current - original),
            "collisions",
            len(rows) - len(current),
        )
        expected = {
            "actual": [(2, 3, 0), (0, 1, 0), (2, 2, 0), (1, 1, 0)],
            "description": [(0, 1, 0), (0, 1, 0), (0, 0, 0), (1, 0, 1)],
            "occurrence": [(0, 1, 0), (0, 1, 0), (0, 0, 0), (1, 1, 0)],
        }
        index = ("front", "back", "swap", "repeat").index(scenario)
        assert (
            len(original - current),
            len(current - original),
            len(rows) - len(current),
        ) == expected[scheme][index]
