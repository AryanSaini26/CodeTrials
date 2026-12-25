"""Summarize shadow evaluation alongside independent labels without gating a build."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter


class Observation(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)
    case: str = Field(min_length=1)
    verdict: Literal["flag", "pass", "unknown"]
    regression: bool | None
    extra_ms: int | None = Field(default=None, ge=0)
    decision_changed: bool | None = None


def summarize(rows: list[Observation]) -> dict[str, int]:
    seen: set[str] = set()
    totals: Counter[str] = Counter(
        dict.fromkeys(
            (
                "total",
                "unreviewed",
                "inconclusive",
                "scored",
                "false_flags",
                "misses",
                "true_flags",
                "true_passes",
                "timed",
                "extra_ms",
                "decisions_recorded",
                "decisions_changed",
            ),
            0,
        )
    )
    for row in rows:
        if row.case in seen:
            raise ValueError(f"duplicate case {row.case}")
        seen.add(row.case)
        totals["total"] += 1
        if row.extra_ms is not None:
            totals["timed"] += 1
            totals["extra_ms"] += row.extra_ms
        if row.decision_changed is not None:
            totals["decisions_recorded"] += 1
            totals["decisions_changed"] += int(row.decision_changed)
        if row.regression is None:
            totals["unreviewed"] += 1
        if row.verdict == "unknown":
            totals["inconclusive"] += 1
        elif row.regression is not None:
            totals["scored"] += 1
            if row.verdict == "flag":
                totals["true_flags" if row.regression else "false_flags"] += 1
            else:
                totals["misses" if row.regression else "true_passes"] += 1
    return dict(totals)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("observations", type=Path)
    args = parser.parse_args()
    rows = TypeAdapter(list[Observation]).validate_json(args.observations.read_bytes())
    print(json.dumps(summarize(rows), sort_keys=True))


if __name__ == "__main__":
    main()
