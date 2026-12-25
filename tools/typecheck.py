"""Strictly check the same package users install, plus the current tests."""

import subprocess

if __name__ == "__main__":
    raise SystemExit(subprocess.call(["pyright"]))
