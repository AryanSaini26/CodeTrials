"""Deliberately corrupt a verdict only here, outside the live pilot."""

from shadow_review import compare, exercise


def miss(before, after):
    result = compare(before, after)
    result["observed_regressions"] = []
    return result


assert exercise() == (625, [])
n, errors = exercise(subject=miss)
assert n == 625 and len(errors) == 96
assert exercise(errors[0]["case"], miss) == (1, errors[:1])
print("Seeded control", n, len(errors), errors[0])

import json  # noqa: E402
from pathlib import Path  # noqa: E402
from tempfile import TemporaryDirectory  # noqa: E402

from shadow_review import aggregate  # noqa: E402

with TemporaryDirectory() as directory:
    path = Path(directory) / "shadow.json"
    path.write_text(
        json.dumps(
            dict(
                normal_ci="success",
                checked=625,
                observation=dict(case="head-1", verdict="pass", regression=None, extra_ms=2),
            )
        )
    )
    result = aggregate([path])
    assert result["unreviewed"] == 1
    assert result["reproduction_attempts"] == result["jobs_timed"] == 0
    report = json.loads(path.read_text())
    report.update(reproduced=False, ci_job_ms=9000)
    path.write_text(json.dumps(report))
    result = aggregate([path])
    assert result["reproduction_attempts"] == 1 and result["reproduced"] == 0
    assert result["jobs_timed"] == 1 and result["ci_job_ms"] == 9000
    try:
        aggregate([path, path])
    except ValueError:
        pass
    else:
        raise AssertionError("duplicate revision counted twice")
