"""Run controlled MCP client sessions in memory. Install the SDK in an isolated env first."""

import argparse
import itertools
import json
import sys
from pathlib import Path

import anyio
from jsonschema import SchemaError

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from codetrials.release.session import SCENARIOS, accepts, case

v1 = {"type": "object", "properties": {"id": {"type": "integer"}}, "required": ["id"]}
v2 = {
    "type": "object",
    "properties": {"id": {"type": "integer"}, "status": {"type": "string"}},
    "required": ["id", "status"],
}
schemas = dict(
    stable=v1,
    optional={**v2, "required": ["id"]},
    required=v2,
    rename={
        "type": "object",
        "properties": {"job_id": {"type": "integer"}},
        "required": ["job_id"],
    },
)
payloads = dict(
    stable={"id": 41},
    optional={"id": 41, "status": "queued"},
    required={"id": 41, "status": "queued"},
    rename={"job_id": 41},
)


def check_local(data):
    if isinstance(data, dict):
        if data.keys() & {"$ref", "$recursiveRef", "$dynamicRef", "$schema", "$id"}:
            raise ValueError("Use a self-contained schema without reference or dialect keywords")
        for value in data.values():
            check_local(value)
    elif isinstance(data, list):
        for value in data:
            check_local(value)


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Repeated JSON key")
        result[key] = value
    return result


def load_fixture(path):
    with path.open("rb") as source:
        raw = source.read(65537)
    if len(raw) > 65536:
        raise ValueError("Fixture exceeds 64 KiB")
    data = json.loads(raw, object_pairs_hook=unique)
    json.dumps(data, allow_nan=False)
    if not isinstance(data, dict) or set(data) != {"old", "new"}:
        raise ValueError("Supply old and new")
    catalogs = {}
    samples = {}
    for key, tag in (("old", "stable"), ("new", "custom")):
        item = data[key]
        if not isinstance(item, dict) or set(item) != {"schema", "reply"}:
            raise ValueError("Each version needs a schema and a reply")
        schema, reply = item["schema"], item["reply"]
        if (
            not isinstance(schema, dict)
            or schema.get("type") != "object"
            or not isinstance(reply, dict)
        ):
            raise ValueError("Use object schemas and object replies")
        check_local(schema)
        if not accepts(reply, schema):
            raise ValueError(f"The {key} fixture does not match its own schema")
        catalogs[tag] = schema
        samples[tag] = reply
    return catalogs, samples


async def main(args):
    catalogs, samples = load_fixture(args.fixture) if args.fixture else (schemas, payloads)
    shapes = ["custom"] if args.fixture else catalogs
    failed = False
    for shape, scenario, iteration in itertools.product(shapes, SCENARIOS, range(1, args.runs + 1)):
        with anyio.fail_after(15):
            res = await case(scenario, shape, catalogs, samples)
        if res["outcome"] != "accepted":
            failed = True
        print(json.dumps(dict(repeat=iteration, **res)), flush=True)
    return int(failed and args.fail_on_rejection)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--fixture", type=Path, help="Two trusted, synthetic tool versions")
    parser.add_argument("--fail-on-rejection", action="store_true")
    args = parser.parse_args()
    if not 1 <= args.runs <= 50:
        parser.error("Use 1 to 50 runs")
    try:
        sys.exit(anyio.run(main, args))
    except SchemaError:
        parser.error("Use a valid self-contained JSON Schema for each version")
    except RecursionError:
        parser.error("The sample is nested too deeply")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
