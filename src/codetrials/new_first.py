"""Put new pytest IDs first, preserving the entire proposed selection and full run."""

import argparse
from pathlib import Path

from codetrials.job_evidence import Inventory, Plan, Selection, parse


def prioritize(before: Inventory, after: Inventory, selection: Selection) -> Selection:
    if before.runtime.commit != selection.base or after.runtime.commit != selection.head:
        raise ValueError("Collections must match both revisions")
    if before.runtime.model_dump(exclude={"commit"}) != after.runtime.model_dump(
        exclude={"commit"}
    ):
        raise ValueError("Use the same test environment for both collections")
    if len(set(before.nodeids)) != len(before.nodeids):
        raise ValueError("Duplicate base test")
    # Plan.jobs checks the head collection for duplicates, absent selectors,
    # and overlapping files. Flatten one shard without changing the full run.
    plan = Plan(
        run="priority",
        configuration="priority",
        shards=1,
        attempts=1,
        selection=selection,
        inventory=after,
    )
    jobs = plan.jobs()
    old = set(before.nodeids)
    added = sorted(n for n in after.nodeids if n not in old)
    original = jobs["early-1-1"].nodeids if "early-1-1" in jobs else []
    return Selection(
        schema=selection.format,
        base=selection.base,
        head=selection.head,
        changed_tests=[],
        selectors=added + [n for n in original if n in old],
    )


def main(argv: list[str]) -> None:
    parser = argparse.ArgumentParser(
        prog="codetrials order-new",
        description="Put new IDs first and retain every early selector.",
    )
    for name in ("selection", "base", "head"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args(argv)
    try:
        plan = prioritize(
            parse(Inventory, Path(args.base).read_bytes()),
            parse(Inventory, Path(args.head).read_bytes()),
            parse(Selection, Path(args.selection).read_bytes()),
        )
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(plan.model_dump_json(by_alias=True, indent=2))
