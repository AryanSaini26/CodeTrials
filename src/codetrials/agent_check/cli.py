"""Local comparison and portable pytest regression export for tool adapters."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

from codetrials.agent_check import verdict
from codetrials.agent_check.check import Suite, compare
from codetrials.rollback.protocol import Environment, Object, Unavailable, parse, read

_TEST = """

def test_tool_contract(tmp_path, monkeypatch):
    import copy
    import runpy
    from pathlib import Path

    root = Path(__file__).parent
    monkeypatch.syspath_prepend(str(root))
    monkeypatch.chdir(tmp_path)
    adapter = runpy.run_path(str(root / "adapter.py"))
    case = json.loads((root / "request.json").read_text(encoding="utf-8"))
    req = case["request"]
    assert same(adapter["direct"](copy.deepcopy(req["arguments"])), req["expect"]), "direct"
    trace = adapter["trace"](copy.deepcopy(req["arguments"]))
    assert mismatches(req, case["review"], trace) == []
"""


def export(folder: Path, suite: Suite, report: Object, env: Environment) -> None:
    # Keep a single failing request. A repair exports the previously failing case.
    rows: list[Object] = report["requests"]
    index = next(
        (i for i, row in enumerate(rows) if row["new"]),
        next((i for i, row in enumerate(rows) if row["old"]), 0),
    )
    case = {"review": suite.review, "request": suite.requests[index].model_dump()}
    adapter = read(env.adapter)
    pins = read(env.pins) if env.pins else None
    rules = Path(verdict.__file__).read_text(encoding="utf-8")
    folder.mkdir(mode=0o700)
    (folder / ".gitignore").write_text("*\n")
    (folder / "adapter.py").write_bytes(adapter)
    (folder / "request.json").write_text(json.dumps(case, indent=2) + "\n")
    (folder / "test_contract.py").write_text(rules + _TEST, encoding="utf-8")
    if pins:
        (folder / "requirements.txt").write_bytes(pins)


def summary(report: Object) -> str:
    lines = [f"### Tool contract check — {report['status']}", ""]
    if "error" in report:
        return "\n".join([*lines, report["error"], ""])
    for side, build in report["environments"].items():
        versions = ", ".join(f"{name} {v}" for name, v in sorted(build["versions"].items()))
        lines.append(f"- {side.title()} · Python {build['python']} · {versions}")
    lines.extend(
        [
            "",
            f"Fresh workers per version: {report['repeats']}. All direct controls matched.",
            "",
            "| Request | Verdict | Old deviations | New deviations |",
            "|---|---|---|---|",
        ]
    )
    for row in report["requests"]:
        old, new = (", ".join(row[key]) or "—" for key in ("old", "new"))
        lines.append(f"| {row['name']} | {row['status']} | {old} | {new} |")
    return "\n".join(lines) + "\n"


async def run(
    suite: Suite, old: Environment, new: Environment, repeats: int, timeout: float
) -> Object:
    try:
        return await compare(suite, old, new, repeats, timeout)
    except (ValueError, RecursionError):
        raise Unavailable("invalid or incomplete adapter trace") from None


def main(argv: list[str]) -> None:
    command = argparse.ArgumentParser(
        prog="codetrials agent-check",
        description="Check logical requests through two trusted local tool adapters.",
    )
    command.add_argument("case", type=Path, help="JSON suite of synthetic requests")
    for side in ("old", "new"):
        command.add_argument(f"--{side}", type=Path, required=True, help="trusted adapter file")
        command.add_argument(f"--{side}-python", type=Path, default=Path(sys.executable))
        command.add_argument(f"--{side}-pins", type=Path, help="package==version lines")
    command.add_argument("--repeats", type=int, default=2, help="fresh workers per side (2-10)")
    command.add_argument("--timeout", type=float, default=30, help="seconds per operation")
    command.add_argument("--export", type=Path, help="private pytest test and candidate source")
    command.add_argument("--summary", type=Path, help="append a Markdown job summary")
    command.add_argument("--json", action="store_true", help="redacted machine-readable report")
    args = command.parse_args(argv)
    old = Environment(args.old_python, args.old, args.old_pins)
    new = Environment(args.new_python, args.new, args.new_pins)
    try:
        if not 0.05 <= args.timeout <= 120 or not 2 <= args.repeats <= 10:
            raise Unavailable("expected timeout in 0.05-120 and repeats in 2-10")
        suite = Suite.model_validate(parse(read(args.case)))
        data = asyncio.run(run(suite, old, new, args.repeats, args.timeout))
        if args.export:
            export(args.export, suite, data, new)
    except Unavailable as error:
        data = {"status": "inconclusive", "error": str(error)}
    except FileExistsError:
        data = {"status": "inconclusive", "error": "export directory already exists"}
    except (OSError, ValueError, RecursionError):
        data = {"status": "inconclusive", "error": "check the suite and local paths"}
    if args.summary:
        try:
            with args.summary.open("a", encoding="utf-8") as output:
                output.write(summary(data))
        except OSError:
            data = {"status": "inconclusive", "error": "could not append summary"}
    print(json.dumps(data, sort_keys=True, indent=2) if args.json else summary(data))
    if data["status"] != "passed":
        raise SystemExit(1 if data["status"] == "failed" else 2)
