"""Synthetic v1 records. No IO or external queue."""


def prepare(seed):
    return seed


def observe(job):
    match job["type"]:
        case "route":
            return {"assigned": job.get("team", "general")}
        case "time":
            return {"milliseconds": job["due"]}
        case "notice":
            return {"deliveries": job["deliveries"]}
        case "cursor":
            return {"batch": job["batch"], "offset": job.get("offset", 0)}
    return None


def retry(job):
    if job["type"] == "notice" and not job.get("sent"):
        job["deliveries"] += 1
        job["sent"] = True
    return job
