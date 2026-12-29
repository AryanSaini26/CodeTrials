"""Deliberate regressions for local tests. No external services."""

import trace_adapter as client


def resume(event: client.Data) -> client.Data:
    return client.resume(event, repeat=True)


def capture(event: client.Data) -> client.Data:
    match event["request"]["kind"]:
        case "approval":
            return client.send(event, cancel=True)
        case "resume":
            return resume({**event, "checkpoint": client.pause(event)})
        case "search":
            return {"report": "empty"}
        case "cleanup":
            return {"owner": "missing", "active": 0}
        case "metrics":
            return {"ordinary": 5, "historical": "15"}
        case _:
            raise ValueError("Unknown case")
