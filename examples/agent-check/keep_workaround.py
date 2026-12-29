"""Control. Upgrade the worker but leave optional strict conversion disabled."""

import handoff


def prepare(args):
    return handoff.prepare(args, strict=False)


def observe(saved):
    return handoff.observe(saved, strict=False)
