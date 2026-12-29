"""Compatible controls retain data before and after migration."""

from legacy import observe  # noqa: F401


def prepare(seed):
    match seed["type"]:
        case "route":
            seed["assignee"] = seed["team"]
        case "time":
            seed["seconds"] = seed["due"] // 1000
        case "notice":
            seed["delivered"] = seed["sent"]
        case "cursor":
            seed.pop("offset")
    return seed


def retry(job):
    return job
