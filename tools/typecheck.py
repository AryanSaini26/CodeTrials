"""Run strict Pyright over the complete editable install, including compatibility modules.

Pyright cannot follow pkgutil.extend_path. Merge both source roots in a clean,
short-lived directory so it sees the same imports as the development interpreter.
"""

import shutil
import subprocess
import tempfile
from pathlib import Path


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory(prefix="codetrials-types-") as tmp:
        stage = Path(tmp)
        for source in ("src", "compat"):
            for path in (root / source).rglob("*"):
                if path.suffix not in (".py", ".pyi"):
                    continue
                dest = stage / "src" / path.relative_to(root / source)
                if dest.exists():
                    raise ValueError(f"Duplicate module: {dest.relative_to(stage)}")
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(path, dest)
        for folder in ("sdk", "tests", "tools"):
            shutil.copytree(
                root / folder, stage / folder, ignore=shutil.ignore_patterns("__pycache__")
            )
        shutil.copyfile(root / "pyproject.toml", stage / "pyproject.toml")
        (stage / ".venv").symlink_to(root / ".venv", target_is_directory=True)
        return subprocess.run(["pyright"], cwd=stage, check=False).returncode


if __name__ == "__main__":
    raise SystemExit(main())
