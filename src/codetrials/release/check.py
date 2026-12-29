"""Compare explicit samples in both release directions and evaluate tool lists offline."""

import importlib.metadata as metadata
import json
from collections import Counter
from dataclasses import dataclass
from importlib.resources import files
from pathlib import Path
from typing import Any, Protocol, cast

import anyio
from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError as SchemaViolation
from mcp.types import ListToolsResult
from pydantic import ValidationError

from .session import SCENARIOS, Object, case

PROTOCOLS = ("2025-11-25", "2026-07-28")


class InputProblem(ValueError):
    """Messages are fixed strings, never from a sample."""


def _unique(pairs: list[tuple[str, Any]]) -> Object:
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise InputProblem("Duplicate JSON key")
    return obj


def _object(data: Any) -> Object:
    if not isinstance(data, dict):
        raise InputProblem("Expected a JSON object")
    return cast(Object, data)


def load(path: Path, limit: int = 65536) -> Object:
    with path.open("rb") as f:
        raw = f.read(limit + 1)
    if len(raw) > limit:
        raise InputProblem(f"Input exceeds {limit} bytes")
    data = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique)
    # Also exclude numbers that overflowed during decoding.
    json.dumps(data, allow_nan=False, ensure_ascii=False).encode("utf-8")
    return _object(data)


def _local(data: Any, depth: int = 0) -> None:
    if depth > 32:
        raise InputProblem("Schema exceeds 32 levels")
    if isinstance(data, dict):
        obj = _object(data)
        if obj.keys() & {"$ref", "$recursiveRef", "$dynamicRef", "$schema", "$id"}:
            raise InputProblem("Use self-contained object schemas without references or dialects")
        for v in obj.values():
            _local(v, depth + 1)
    elif isinstance(data, list):
        for child in cast(list[Any], data):
            _local(child, depth + 1)


class _Validator(Protocol):
    def validate(self, value: Object, /) -> None: ...


def _error(validator: _Validator, value: Object) -> SchemaViolation | None:
    try:
        validator.validate(value)
    except SchemaViolation as exc:
        return exc
    return None


@dataclass
class Release:
    schema: Object
    replies: list[Object]

    @classmethod
    def parse(cls, data: Any) -> "Release":
        obj = _object(data)
        if set(obj) not in ({"schema", "reply"}, {"schema", "replies"}):
            raise InputProblem("Supply schema and either reply or replies for each version")
        schema = _object(obj["schema"])
        values = obj["replies"] if "replies" in obj else [obj["reply"]]
        _local(schema)
        if schema.get("type") != "object":
            raise InputProblem("Expected type object in each sample schema")
        if not isinstance(values, list) or not 1 <= len(cast(list[Any], values)) <= 16:
            raise InputProblem("Supply one to sixteen sample replies per version")
        replies = [_object(v) for v in cast(list[Any], values)]
        Draft202012Validator.check_schema(schema)
        validator = Draft202012Validator(schema)
        if any(_error(validator, v) is not None for v in replies):
            raise InputProblem("A sample failed its own schema")
        return cls(schema, replies)


async def compare(data: Object, replay: bool) -> tuple[list[Object], Object | None]:
    if set(data) != {"old", "new"}:
        raise InputProblem("Supply exactly old and new")
    versions = {k: Release.parse(data[k]) for k in ("old", "new")}
    comparisons: list[Object] = []
    example: Object | None = None
    for direction, start, end in (("upgrade", "old", "new"), ("rollback", "new", "old")):
        source, target = versions[start], versions[end]
        validator = Draft202012Validator(target.schema)
        for idx, reply in enumerate(source.replies):
            error = _error(validator, reply)
            row: Object = {
                "direction": direction,
                "sample": idx + 1,
                "accepted": error is None,
                "keyword": None if error is None else error.validator,
            }
            if replay:
                # The first target reply is only used for fresh and before-call controls.
                schemas = {"stable": source.schema, "custom": target.schema}
                payloads = {"stable": reply, "custom": target.replies[0]}
                sessions: list[Object] = []
                for schedule in SCENARIOS:
                    with anyio.fail_after(15):
                        result = await case(schedule, "custom", schemas, payloads)
                    sessions.append(
                        {k: result[k] for k in ("scenario", "protocol", "trace", "outcome")}
                    )
                row["sessions"] = sessions
            row["failed"] = error is not None or any(
                t["outcome"] != "accepted" for t in row.get("sessions", [])
            )
            if row["failed"] and example is None:
                example = {
                    start: {"schema": source.schema, "reply": reply},
                    end: {"schema": target.schema, "reply": target.replies[0]},
                }
            comparisons.append(row)
    return comparisons, example


def _catalog(snapshot: Object) -> list[Object]:
    tools = snapshot.get("tools")
    if not isinstance(tools, list) or len(cast(list[Any], tools)) > 512:
        raise InputProblem("Pass a complete tools array, at most 512 entries")
    if snapshot.get("nextCursor") is not None:
        raise InputProblem("Join all catalog pages before comparing")
    return [_object(t) for t in cast(list[Any], tools)]


def check_catalog(current: Object, prior: Object | None) -> Object:
    """Only validate *structure*. Do not evaluate tool-supplied schemas or references."""
    tools = _catalog(current)
    baseline = _catalog(prior) if prior is not None else None

    def evaluate(rows: list[Object]) -> Object:
        names = [s.get("name") for s in rows if isinstance(s.get("name"), str)]
        repeated = sum(n > 1 for n in Counter(names).values())
        parsers: dict[str, Any] = {}
        checks: dict[str, Any] = {}
        for version in PROTOCOLS:
            source = files(__package__).joinpath(version + ".json")
            schema = json.loads(source.read_text(encoding="utf-8"))
            envelope: Object = {"tools": rows}
            if version == PROTOCOLS[1]:
                envelope.update(cacheScope="private", resultType="complete", ttlMs=0)
            error = _error(Draft202012Validator(schema), envelope)
            if error is None:
                checks[version] = {"accepted": True}
            else:
                # Keep contract and example values out of CI logs.
                path = list(error.absolute_path)
                offset = path[1] if len(path) >= 2 and isinstance(path[1], int) else None
                checks[version] = {
                    "accepted": False,
                    "tool_index": offset,
                    "field": path[2] if len(path) > 2 else "tools",
                    "keyword": error.validator,
                }
        try:
            ListToolsResult.model_validate({"tools": rows})
            parsers["python"] = True
        except ValidationError:
            parsers["python"] = False
        return {
            "tools": len(rows),
            "protocols": checks,
            "parser": parsers,
            "duplicate_names": repeated,
            "failed": bool(
                repeated or not parsers["python"] or any(not c["accepted"] for c in checks.values())
            ),
        }

    result: Object = {"candidate": evaluate(tools)}
    if baseline is not None:
        before = evaluate(baseline)
        result["baseline"] = before
        result["regressed"] = [
            v
            for v in PROTOCOLS
            if before["protocols"][v]["accepted"]
            and not result["candidate"]["protocols"][v]["accepted"]
        ]
        old_by_name = {t["name"]: t for t in baseline if isinstance(t.get("name"), str)}
        result["unchanged_tools"] = sum(
            1 for t in tools if isinstance(t.get("name"), str) and old_by_name.get(t["name"]) == t
        )
        result["removed_tools"] = len(
            old_by_name.keys() - {t["name"] for t in tools if isinstance(t.get("name"), str)}
        )
    return result


def inspect_release(
    samples: Path | None, catalog: Path | None, prior: Path | None, replay: bool
) -> tuple[Object, Object | None]:
    report: Object = {
        "format": "codetrials.release.v1",
        "python_sdk": metadata.version("mcp"),
        "jsonschema": metadata.version("jsonschema"),
        "replay": replay,
    }
    failed = False
    example = None
    if samples:
        comparisons, example = anyio.run(compare, load(samples), replay)
        report["comparisons"] = comparisons
        failed = any(row["failed"] for row in comparisons)
    if catalog:
        result = check_catalog(load(catalog, 1048576), load(prior, 1048576) if prior else None)
        report["catalog"] = result
        failed = failed or result["candidate"]["failed"]
    report["verdict"] = "block" if failed else "pass"
    return report, example


def inspect_plan(
    old_path: Path, new_path: Path, tool: str | None = None, common: bool = False
) -> tuple[Object, Object | None]:
    """Match by tool name, log only positional indexes, optionally return a private witness."""
    from .planner import Unsupported, plan

    def index(snapshot: Object) -> dict[str, tuple[int, Object]]:
        result: dict[str, tuple[int, Object]] = {}
        for i, row in enumerate(_catalog(snapshot)):
            name = row.get("name")
            if not isinstance(name, str) or not name or name in result:
                raise InputProblem("Expected unique nonempty tool names in each catalog")
            result[name] = (i, row)
        return result

    baseline = load(old_path, 1048576)
    candidate = load(new_path, 1048576)
    old, new = index(baseline), index(candidate)
    if tool is not None and (tool not in old or tool not in new):
        raise InputProblem("Select a tool present in both catalogs")
    catalog = check_catalog(candidate, baseline)
    rows: list[Object] = []
    fixture: Object | None = None
    unsupported = catalog["baseline"]["failed"] or catalog["candidate"]["failed"]
    blocked = False
    for name in [tool] if tool is not None else sorted(old.keys() & new.keys()):
        i, a = old[name]
        j, b = new[name]
        row: Object = {"old_index": i, "new_index": j}
        rows.append(row)
        try:
            result = plan(a.get("outputSchema"), b.get("outputSchema"))
        except Unsupported as exc:
            unsupported = True
            row.update(status="review", reason=str(exc))
            continue
        breaks = result.upgrade is not None or result.rollback is not None
        blocked |= breaks
        row.update(
            status="block" if breaks else "pass",
            upgrade_witness=result.upgrade is not None,
            rollback_witness=result.rollback is not None,
            shared_reply=result.shared is not None,
        )
        if tool is not None and (common or breaks):
            if common and result.shared is None:
                raise InputProblem("These contracts have no common reply")
            fixture = result.fixture(a["outputSchema"], b["outputSchema"], common)
            if len(json.dumps(fixture, ensure_ascii=False, separators=(",", ":")).encode()) > 65536:
                raise InputProblem("Generated sample exceeds the replay limit")
    removed = len(old.keys() - new.keys())
    if not rows or (tool is None and removed):
        unsupported = True
    verdict = "block" if blocked else "review" if unsupported else "pass"
    return {
        "format": "codetrials.reply-plan.v1",
        "catalog": catalog,
        "added_tools": len(new.keys() - old.keys()),
        "replies": rows,
        "incomplete": unsupported,
        "verdict": verdict,
    }, fixture
