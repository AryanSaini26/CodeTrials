"""Prepare two disposable Python environments, verify their pins and replay offline."""

import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent


def main():
    prefect = "--prefect" in sys.argv
    options = [x for x in sys.argv[1:] if x != "--prefect"]
    fixture = "persisted.json" if prefect else "usage.json"
    adapter = "prefect_record.py" if prefect else "conversation.py"
    stem = "prefect-" if prefect else ""
    command = [sys.executable, "-m", "codetrials.entry", "rollback", str(HERE / fixture)]
    with TemporaryDirectory(prefix="ct-sdk-") as temp:
        for side in ("old", "new"):
            target = Path(temp) / side
            interpreter = target / (
                "Scripts/python.exe" if sys.platform == "win32" else "bin/python"
            )
            pins = HERE / f"{stem}{side}.txt"
            subprocess.run(["uv", "venv", "--python", sys.executable, target], check=True)
            subprocess.run(["uv", "pip", "sync", "--python", interpreter, pins], check=True)
            subprocess.run(["uv", "pip", "check", "--python", interpreter], check=True)
            command.extend(
                [
                    "--" + side,
                    str(HERE / adapter),
                    "--" + side + "-python",
                    str(interpreter),
                    "--" + side + "-pins",
                    str(pins),
                ]
            )
        return subprocess.call(command + options)


if __name__ == "__main__":
    raise SystemExit(main())
