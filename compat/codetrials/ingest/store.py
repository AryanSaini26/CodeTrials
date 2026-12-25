"""Persist ingested agent work items under ``.codetrials/ingest/``."""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path
from typing import cast

from codetrials.ingest.models import AgentWorkItem, SourceType
from codetrials.risk import scan_and_redact


class IngestStore:
    """File-backed store for ingested agent work items."""

    def __init__(self, repo_root: Path) -> None:
        self.root = repo_root / ".codetrials" / "ingest"
        self.root.mkdir(parents=True, exist_ok=True)

    def work_dir(self, work_item_id: str) -> Path:
        return self.root / work_item_id

    def save(
        self,
        work_item: AgentWorkItem,
        *,
        source_payload: dict[str, object] | None = None,
        diff_text: str | None = None,
        trace_text: str | None = None,
    ) -> AgentWorkItem:
        """Write a work item and its artifacts; returns the stored item."""
        directory = self.work_dir(work_item.id)
        directory.mkdir(parents=True, exist_ok=True)
        stored = work_item
        if diff_text is not None:
            redacted = scan_and_redact(diff_text, "ingest.diff").text
            (directory / "diff.patch").write_text(redacted, encoding="utf-8")
            stored = _with(stored, diff_path="diff.patch")
        if trace_text is not None:
            (directory / "trace.jsonl").write_text(trace_text, encoding="utf-8")
            stored = _with(stored, trace_path="trace.jsonl")
        if source_payload is not None:
            (directory / "source.json").write_text(
                json.dumps(source_payload, indent=2, default=str), encoding="utf-8"
            )
        (directory / "metadata.json").write_text(
            json.dumps(asdict(stored), indent=2), encoding="utf-8"
        )
        return stored

    def get(self, work_item_id: str) -> AgentWorkItem | None:
        path = self.work_dir(work_item_id) / "metadata.json"
        if not path.is_file():
            return None
        return _work_item_from_dict(
            cast("dict[str, object]", json.loads(path.read_text(encoding="utf-8")))
        )

    def list_work_items(self) -> tuple[AgentWorkItem, ...]:
        items: list[AgentWorkItem] = []
        for directory in self.root.iterdir():
            if not directory.is_dir():
                continue
            item = self.get(directory.name)
            if item is not None:
                items.append(item)
        return tuple(sorted(items, key=lambda item: (item.created_at, item.id)))

    def latest(self) -> AgentWorkItem | None:
        items = self.list_work_items()
        return items[-1] if items else None

    def resolve(self, identifier: str) -> AgentWorkItem | None:
        if identifier == "latest":
            return self.latest()
        return self.get(identifier)


def _with(item: AgentWorkItem, **changes: str) -> AgentWorkItem:
    from dataclasses import replace

    return replace(item, **changes)


def _work_item_from_dict(data: dict[str, object]) -> AgentWorkItem:
    return AgentWorkItem(
        id=str(data["id"]),
        source_type=cast("SourceType", data["source_type"]),
        source_ref=str(data["source_ref"]),
        agent_name=str(data["agent_name"]),
        created_at=str(data["created_at"]),
        agent_vendor=_opt(data.get("agent_vendor")),
        requested_by=_opt(data.get("requested_by")),
        repo_path=_opt(data.get("repo_path")),
        base_ref=_opt(data.get("base_ref")),
        head_ref=_opt(data.get("head_ref")),
        diff_path=_opt(data.get("diff_path")),
        trace_path=_opt(data.get("trace_path")),
        prompt_summary=_opt(data.get("prompt_summary")),
        raw_source_artifact=_opt(data.get("raw_source_artifact")),
    )


def _opt(value: object) -> str | None:
    return None if value is None else str(value)
