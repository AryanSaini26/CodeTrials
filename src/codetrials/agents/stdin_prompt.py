"""Execute a command with a prompt file connected directly to stdin."""

from __future__ import annotations

import os
import sys
from pathlib import Path


def main() -> None:
    """Replace this wrapper process so timeouts still target the real agent."""
    arguments = sys.argv[1:]
    if "--" not in arguments:
        raise SystemExit("usage: stdin_prompt PROMPT_FILE -- COMMAND [ARG ...]")
    separator = arguments.index("--")
    if separator != 1 or len(arguments) < 3:
        raise SystemExit("usage: stdin_prompt PROMPT_FILE -- COMMAND [ARG ...]")
    prompt_file = Path(arguments[0])
    command = arguments[2:]
    descriptor = os.open(prompt_file, os.O_RDONLY)
    try:
        os.dup2(descriptor, sys.stdin.fileno())
    finally:
        os.close(descriptor)
    os.execvp(command[0], command)


if __name__ == "__main__":
    main()
