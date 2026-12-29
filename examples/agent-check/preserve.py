"""Keep explicit nulls in the logical request, including after restart."""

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
    restored = json.loads(json.dumps(args))
    return {
        "admitted": True,
        "approved": args,
        "restored": restored,
        "calls": [restored],
        "outcome": direct(restored),
    }
