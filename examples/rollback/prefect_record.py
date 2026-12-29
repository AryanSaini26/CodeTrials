"""Only the bundled literal legacy string and its known JSON encoding are accepted."""

import json
import os

os.environ["PREFECT_SERVER_ANALYTICS_ENABLED"] = "false"
from prefect.results import ResultRecord

LEGACY = {
    "serializer": {"type": "json"},
    "data": '"hello"',
    "prefect_version": "2.20.0",
    "expiration": None,
}


def decode(record):
    return ResultRecord.deserialize(json.dumps(record, allow_nan=False).encode())


# Never let an external record choose a serializer. In particular no pickle or
# caller-provided decoder may be dispatched by this example.
WIRE = json.loads(decode(LEGACY).serialize())


def prepare(seed):
    if seed == LEGACY:
        return json.loads(decode(seed).serialize())
    return None


def observe(saved):
    if saved != WIRE:
        return None
    record = decode(saved)
    return {"message": record.result, "origin": record.metadata.prefect_version}


def retry(saved):
    if saved == WIRE:
        return json.loads(decode(saved).serialize())
    return None
