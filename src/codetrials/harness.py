"""Reconcile a rectangle of recorded SWE-bench runs against pre-run controls."""

import argparse
import csv
import json
from collections import Counter
from pathlib import Path
from typing import Any, Self

from pydantic import BaseModel, ConfigDict, Field, StrictInt, model_validator


class Run(BaseModel):
    model_config = ConfigDict(strict=True, extra="ignore")
    issue: str = Field(min_length=1)
    agent: str = Field(min_length=1)
    base: str = Field(pattern=r"^[a-f0-9]{40}$")
    dataset: str = Field(pattern=r"^[a-f0-9]{40}$")
    image_id: str = Field(pattern=r"^sha256:[a-f0-9]{64}$")
    patch: str = Field(pattern=r"^[a-f0-9]{64}$")
    FAIL_TO_PASS: list[StrictInt] = Field(min_length=2, max_length=2)
    PASS_TO_PASS: list[StrictInt] = Field(min_length=2, max_length=2)
    verdict: str
    published: bool | None = None

    @model_validator(mode="after")
    def check(self) -> Self:
        if min(*self.FAIL_TO_PASS, *self.PASS_TO_PASS) < 0 or not sum(self.FAIL_TO_PASS):
            raise ValueError("Expected nonnegative counts and at least one repair check")
        resolved = not (self.FAIL_TO_PASS[1] or self.PASS_TO_PASS[1])
        if self.verdict != ("resolved" if resolved else "unresolved"):
            raise ValueError(f"Inconsistent verdict on {self.issue}")
        return self

    def context(self) -> tuple[str, str, str, int, int]:
        return (
            self.base,
            self.dataset,
            self.image_id,
            sum(self.FAIL_TO_PASS),
            sum(self.PASS_TO_PASS),
        )


def audit(runs: list[Run], controls: list[dict[str, str]]) -> dict[str, Any]:
    expected: dict[tuple[str, str], dict[str, str]] = {}
    for row in controls:
        key = row["issue"], row["agent"]
        if key in expected or row["baseline"] != "fail" or row["reference"] != "pass":
            raise ValueError(f"Invalid or duplicate control for {key}")
        if row["published_resolved"] not in ("0", "1"):
            raise ValueError("Missing published outcome")
        expected[key] = row
    issues = {k[0] for k in expected}
    agents = {k[1] for k in expected}
    if not issues or "reference" in agents or len(issues) * len(agents) != len(expected):
        raise ValueError("Expected the same submissions for each issue")
    index = {(r.issue, r.agent): r for r in runs}
    if len(index) != len(runs) or set(index) != set(expected) | {(i, "reference") for i in issues}:
        raise ValueError("Missing, duplicate or unexpected run")
    if len({r.dataset for r in runs}) != 1:
        raise ValueError("Mixed dataset revisions")
    passes: Counter[str] = Counter()
    agreement = 0
    failures: list[dict[str, str]] = []
    for key, row in sorted(expected.items()):
        issue, agent = key
        ref, item = index[issue, "reference"], index[key]
        if ref.verdict != "resolved" or ref.context() != item.context():
            raise ValueError(f"Broken control or differing environment/test counts on {issue}")
        if item.patch != row["patch_sha256"] or item.published != (
            row["published_resolved"] == "1"
        ):
            raise ValueError(f"Input mismatch on {key}")
        resolved = item.verdict == "resolved"
        agreement += int(resolved == item.published)
        passes[agent] += int(resolved)
        if not resolved:
            reason = "repair" if item.FAIL_TO_PASS[1] else "regression"
            if item.FAIL_TO_PASS[1] and item.PASS_TO_PASS[1]:
                reason = "both"
            failures.append({"issue": issue, "agent": agent, "reason": reason})
    return {
        "issues": len(issues),
        "scored": len(expected),
        "passes": dict(passes),
        "resolved": passes.total(),
        "published_agreement": agreement,
        "failures": failures,
    }


def main(argv: list[str]) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("controls", type=Path)
    args = parser.parse_args(argv)
    try:
        data = json.loads(args.report.read_text(encoding="utf-8"))
        with args.controls.open(newline="", encoding="utf-8") as f:
            result = audit([Run.model_validate(r) for r in data["runs"]], list(csv.DictReader(f)))
    except (ValueError, OSError, KeyError, TypeError, csv.Error) as err:
        parser.error(str(err))
    print(json.dumps(result, sort_keys=True, indent=2))
