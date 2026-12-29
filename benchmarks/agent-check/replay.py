"""Replay release pairs against reviewed fixtures. Only --prepare uses the package index."""

import argparse
import json
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[1]
DEMO = ROOT / "examples" / "agent-check"
PAIRS = {
    "agents": ("expenses.json", "strict_sdk.py", "oa0.28.0", "oa0.29.0", 0),
    "fastmcp-regression": ("delivery.json", "tagged.py", "fm3.4.2", "fm3.4.3", 1),
    "fastmcp-fix": ("delivery.json", "tagged.py", "fm4.2.11", "fm4.2.12", 0),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepare", action="store_true", help="install the pinned versions via uv")
    parser.add_argument("--envs", type=Path, default=ROOT / ".codetrials/agent")
    parser.add_argument("--pair", choices=PAIRS)
    parser.add_argument("--output", type=Path, help="new directory for JSON evidence")
    opts = parser.parse_args()
    if opts.output:
        opts.output.mkdir(mode=0o700)
    for name, (suite, file, previous, candidate, expected) in PAIRS.items():
        if opts.pair and opts.pair != name:
            continue
        cmd = [
            sys.executable,
            "-m",
            "codetrials.entry",
            "agent-check",
            str(DEMO / suite),
            "--repeats",
            "5",
            "--timeout",
            "90",
            "--json",
        ]
        for side, release in [("old", previous), ("new", candidate)]:
            env = opts.envs / release
            interpreter = env / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
            pins = BASE / "pins" / (release + ".txt")
            if opts.prepare:
                if not interpreter.exists():
                    subprocess.run(["uv", "venv", "--python", "3.12", env], check=True)
                subprocess.run(
                    ["uv", "pip", "install", "--python", interpreter, "-r", pins], check=True
                )
            cmd += [
                f"--{side}",
                str(DEMO / file),
                f"--{side}-python",
                str(interpreter),
                f"--{side}-pins",
                str(pins),
            ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        report = json.loads(result.stdout)
        print(name, report["status"], flush=True)
        if opts.output:
            (opts.output / f"{name}.json").write_text(result.stdout, encoding="utf-8")
        if result.returncode != expected:
            raise SystemExit(report.get("error", "unexpected contract result"))
        recorded = json.loads((BASE / f"{name}.json").read_text(encoding="utf-8"))
        if report["requests"] != recorded["requests"]:
            raise SystemExit(f"Different request verdicts from {name}.json")


if __name__ == "__main__":
    main()
