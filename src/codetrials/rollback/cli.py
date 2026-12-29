"""Local rollback CLI and opt-in pytest export."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

from codetrials.rollback.check import Case, Result, run
from codetrials.rollback.protocol import Environment, Object, Unavailable, pack, parse, read

_TEST = '''"""Keep this test with its reviewed case. Override local paths in CI."""

import json
import os
import subprocess
import sys
from pathlib import Path


def test_saved_job_survives_rollback():
    folder = Path(__file__).parent
    settings = folder / "local.json"
    defaults = json.loads(settings.read_text()) if settings.exists() else {}
    cmd = [sys.executable, "-m", "codetrials.entry", "rollback", str(folder / "case.json")]
    for key in ("old", "new", "old-python", "new-python", "old-pins", "new-pins"):
        value = os.getenv("CT_" + key.upper().replace("-", "_"), defaults.get(key))
        if value:
            cmd.extend(["--" + key, value])
    subprocess.run(cmd, check=True)
'''


def export(
    folder: Path, result: Result, old: Environment, new: Environment, report: Object
) -> None:
    settings: dict[str, str] = {}
    for side, env in (("old", old), ("new", new)):
        settings[side] = str(env.adapter.absolute())
        settings[side + "-python"] = str(env.python.absolute())
        if env.pins:
            settings[side + "-pins"] = str(env.pins.absolute())
    folder.mkdir(mode=0o700)
    for name, text in {
        ".gitignore": "*\n",
        "local.json": json.dumps(settings, indent=2),
        "case.json": result.witness.model_dump_json(indent=2),
        "test_rollback.py": _TEST,
        "evidence.json": json.dumps(report, indent=2),
    }.items():
        (folder / name).write_text(text + "\n", encoding="utf-8")


def summary(data: Object) -> str:
    lines = [f"### Rollback check — {data['status']}", ""]
    if "error" in data:
        return "\n".join([*lines, data["error"], ""])
    for side in ("old", "new"):
        build = data["environments"][side]
        versions = ", ".join(f"{k} {v}" for k, v in sorted(build["versions"].items()))
        lines.append(
            f"- {side.title()} · Python {build['python']} · {versions} "
            f"· environment {build['installed_sha256'][:12]}"
        )
    lines.extend(["", "| Path | Result | Operation | Rule |", "|---|---|---|---|"])
    for row in data["routes"]:
        path = row["route"].replace("-", " → ")
        rules = ", ".join(row["rules"]) or "—"
        lines.append(f"| {path} | {row['status']} | {row['stage']} | {rules} |")
    lines.extend(["", data["next"], ""])
    return "\n".join(lines)


def explain(result: Result) -> str:
    obs = result.observation
    if obs.outcome == "inconclusive":
        return "Repair the same-version control before comparing releases."
    if obs.outcome == "passed":
        return "Only the listed rules and supported paths were checked. Keep the case for CI."
    first = next(row for row in obs.rows if row.status in ("rejected", "changed"))
    if first.stage == "restore":
        return "Check what the intermediate worker writes back before rolling out this change."
    if first.stage == "retry":
        return "The intermediate worker rejected the retry. Check its writer."
    return (
        "The receiving worker cannot resume this job as expected. Review its reader and defaults."
    )


def main(argv: list[str]) -> None:
    command = argparse.ArgumentParser(
        prog="codetrials rollback",
        description=(
            "Execute trusted local Python adapters on synthetic JSON. This is not a sandbox."
        ),
    )
    command.add_argument("case", type=Path)
    for side in ("old", "new"):
        command.add_argument("--" + side, required=True, type=Path, help="trusted adapter .py")
        command.add_argument("--" + side + "-python", type=Path, default=Path(sys.executable))
        command.add_argument(
            "--" + side + "-pins", type=Path, help="expected package==version lines"
        )
    command.add_argument("--json", action="store_true", help="machine-readable report")
    command.add_argument("--summary", type=Path, help="append a Markdown job summary")
    command.add_argument(
        "--export", type=Path, help="write a private pytest bundle in a NEW directory"
    )
    command.add_argument(
        "--probes", type=int, default=40, help="maximum reduction trials with --export"
    )
    command.add_argument(
        "--timeout", type=float, default=10, help="seconds per operation (0.05 to 120)"
    )
    args = command.parse_args(argv)
    old = Environment(args.old_python, args.old, args.old_pins)
    new = Environment(args.new_python, args.new, args.new_pins)
    try:
        if not 0.05 <= args.timeout <= 120 or not 0 <= args.probes <= 250:
            raise Unavailable("expected timeout in 0.05-120 and probes in 0-250")
        case = Case.model_validate(parse(read(args.case)))
        result = asyncio.run(run(case, old, new, args.timeout, args.probes if args.export else 0))
        data = result.observation.report()
        data.update(
            format="codetrials.rollback.v1",
            next=explain(result),
            reduction=dict(
                probes=result.probes,
                exhausted=result.exhausted,
                original_bytes=len(pack(case.input)),
                final_bytes=len(pack(result.witness.input)),
            ),
        )
        if args.export and data["status"] != "inconclusive":
            export(args.export, result, old, new, data)
            data["next"] += " Saved a private pytest bundle. Review the case before sharing."
    except Unavailable as error:
        data = {"status": "inconclusive", "error": str(error)}
    except FileExistsError:
        data = {"status": "inconclusive", "error": "export directory already exists"}
    except (OSError, ValueError, RecursionError):
        data = {
            "status": "inconclusive",
            "error": "check the case schema, pin files and output paths",
        }
    if args.summary:
        try:
            with args.summary.open("a", encoding="utf-8") as output:
                output.write(summary(data))
        except OSError:
            data = {"status": "inconclusive", "error": "could not append summary"}
    print(json.dumps(data, sort_keys=True) if args.json else summary(data))
    if data["status"] != "passed":
        raise SystemExit(1 if data["status"] == "failed" else 2)
