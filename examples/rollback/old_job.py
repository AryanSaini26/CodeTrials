"""An older worker that drops an unknown field on save."""

from pydantic import BaseModel, ValidationError


class Job(BaseModel):
    ticket: int
    attempt: int = 1


def prepare(seed):
    try:
        return Job.model_validate(seed).model_dump()
    except ValidationError:
        return None


def observe(saved):
    job = Job.model_validate(saved)
    return {"ticket": job.ticket}


def retry(saved):
    job = Job.model_validate(saved)
    job.attempt += 1
    return job.model_dump()
