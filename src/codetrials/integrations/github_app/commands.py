"""Parse `/codetrials ...` commands from issue/PR comments."""

from __future__ import annotations

import re
import shlex
from dataclasses import dataclass, field

_COMMAND_LINE = re.compile(r"(?:^|\s)/codetrials\b([^\n]*)")

# Recognized subcommands.
KNOWN_COMMANDS: frozenset[str] = frozenset(
    {"run", "explain", "rerun", "approve", "reject"}
)


def _empty_options() -> dict[str, str]:
    return {}


@dataclass(frozen=True, slots=True)
class ParsedCommand:
    name: str
    args: tuple[str, ...] = ()
    options: dict[str, str] = field(default_factory=_empty_options)

    @property
    def recognized(self) -> bool:
        return self.name in KNOWN_COMMANDS


def parse_comment_command(text: str) -> ParsedCommand | None:
    """Return the first `/codetrials` command found in a comment, if any."""
    match = _COMMAND_LINE.search(text)
    if match is None:
        return None
    tokens = shlex.split(match.group(1).strip())
    if not tokens:
        return ParsedCommand(name="")
    name = tokens[0]
    args: list[str] = []
    options: dict[str, str] = {}
    for token in tokens[1:]:
        if "=" in token and not token.startswith("-"):
            key, _, value = token.partition("=")
            options[key] = value
        else:
            args.append(token)
    return ParsedCommand(name=name, args=tuple(args), options=options)
