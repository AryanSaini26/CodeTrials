"""Parse the flight-recorder command log into redacted, structured records."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from codetrials.risk import scan_and_redact

_FIELD_SEPARATOR = "\x1f"


@dataclass(frozen=True, slots=True)
class RecordedCommand:
    """One command invocation captured by a PATH shim."""

    timestamp: str
    name: str
    args: tuple[str, ...]

    @property
    def argv(self) -> tuple[str, ...]:
        return (self.name, *self.args)

    @property
    def display(self) -> str:
        return " ".join(self.argv)


def parse_command_log(path: Path) -> tuple[RecordedCommand, ...]:
    """Read a flight log file and return redacted command records.

    Secrets that leaked into command arguments (tokens, passwords) are redacted
    here so the structured artifact never carries them.
    """
    if not path.exists():
        return ()
    records: list[RecordedCommand] = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.strip():
            continue
        fields = line.split("\t")
        if len(fields) < 2:
            continue
        timestamp = fields[0]
        name = scan_and_redact(fields[1], "flight.command").text
        raw_args = fields[2] if len(fields) > 2 else ""
        args = tuple(
            scan_and_redact(arg, "flight.arg").text
            for arg in raw_args.split(_FIELD_SEPARATOR)
            if arg != ""
        )
        records.append(RecordedCommand(timestamp=timestamp, name=name, args=args))
    return tuple(records)
