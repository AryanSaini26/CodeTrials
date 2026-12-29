"""Preserve the agreed field during a retry, without interpreting it."""

from old_job import observe, prepare  # noqa: F401
from old_job import retry as increment


def retry(saved):
    updated = increment(saved)
    if "priority" in saved:
        updated["priority"] = saved["priority"]
    return updated
