"""A deliberately incorrect adapter for a fictional four-row expense report."""

import json


def direct(args):
    if "first" in args and "last" in args:
        return None
    categories = ["food", None, "travel", None]
    rows = [
        i
        for i, category in enumerate(categories, 1)
        if "category" not in args or args["category"] == category
    ]
    if "last" in args:
        rows = rows[-args["last"] :]
    return {"rows": rows[: args.get("first")]}


def trace(args):
    # This workaround erases the category filter while restoring saved work.
    restored = {
        key: value for key, value in json.loads(json.dumps(args)).items() if value is not None
    }
    return {
        "admitted": True,
        "approved": args,
        "restored": restored,
        "calls": [restored],
        "outcome": direct(restored),
    }
