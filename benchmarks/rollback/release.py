"""Four deliberate, independent compatibility mistakes."""


def prepare(seed):
    match seed["type"]:
        case "route":
            seed["assignee"] = seed.pop("team")
        case "time":
            seed["due"] //= 1000
        case "notice":
            seed["delivered"] = seed.pop("sent")
        case "cursor":
            seed.pop("offset")
    return seed


def observe(job):
    match job["type"]:
        case "route":
            return {"assigned": job.get("assignee", job.get("team"))}
        case "time":
            value = job["due"]
            return {"milliseconds": value * 1000 if value < 10**11 else value}
        case "notice":
            return {"deliveries": job["deliveries"]}
        case "cursor":
            return {"batch": job["batch"]}
    return None


def retry(job):
    if job["type"] == "cursor":
        job.pop("offset", None)
    return job
