"""Current five-field plan, with the actual CodeTrials reader."""

from pydantic import ValidationError

from codetrials.job_evidence import Selection


def prepare(seed):
    plan = seed.copy()
    plan.pop("explanation", None)
    return plan


def observe(saved):
    try:
        selection = Selection.model_validate(saved)
    except ValidationError:
        return None
    return {"count": len(selection.changed_tests) + len(selection.selectors)}
