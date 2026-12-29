"""Trusted synthetic adapter that counts all purchases."""


def observe(value):
    if "cents" not in value:
        return None
    return {"total": sum(value["cents"])}
