"""What-if writer and corresponding tolerant reader. Stratum does not emit this field."""

from plan_reader import observe as strict_reader


def prepare(seed):
    return seed


def observe(saved):
    plan = saved.copy()
    plan.pop("explanation", None)
    return strict_reader(plan)
