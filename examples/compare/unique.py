"""Trusted synthetic adapter that collapses equal amounts."""


def observe(value):
    if "cents" not in value:
        return None
    return {"total": sum(set(value["cents"]))}
