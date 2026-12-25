"""AgentOps human-handoff packager.

Packages a risky run for human review. Everything written is public-safe (categories, buckets,
decisions, reason codes, hashes). No source, diffs, prompts, logs, or paths are included.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import cast


@dataclass(frozen=True, slots=True)
class HandoffResult:
    directory: Path
    files: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {"directory": str(self.directory), "files": list(self.files)}


def _hashes(*objects: tuple[str, dict[str, object] | None]) -> dict[str, str]:
    import hashlib

    result: dict[str, str] = {}
    for name, obj in objects:
        if obj is None:
            continue
        result[name] = hashlib.sha256(
            json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
    return result


def build_handoff(
    out_dir: Path,
    *,
    task: dict[str, object] | None,
    routing: dict[str, object] | None,
    trace_summary: dict[str, object] | None,
    monitor: dict[str, object] | None,
    intervention: dict[str, object] | None,
) -> HandoffResult:
    out_dir.mkdir(parents=True, exist_ok=True)
    signals = cast("list[object]", (monitor or {}).get("signals", []))
    reason_codes = cast("list[object]", (monitor or {}).get("reason_codes", []))
    files: list[str] = []

    def _write(name: str, payload: object) -> None:
        (out_dir / name).write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        files.append(name)

    _write("task-summary.json", task or {})
    _write("routing-decision.json", routing or {})
    _write("trace-summary.json", trace_summary or {})
    _write("monitor-result.json", monitor or {})
    _write("intervention.json", intervention or {})
    _write("risky-signals.json", {"signals": signals, "reason_codes": reason_codes})
    _write("evidence-hashes.json", _hashes(
        ("task", task), ("routing", routing), ("trace_summary", trace_summary),
        ("monitor", monitor), ("intervention", intervention),
    ))

    decision = str((monitor or {}).get("decision", "unknown"))
    action = str((intervention or {}).get("action", "unknown"))
    category = str((task or {}).get("task_category", "unknown"))
    (out_dir / "suggested-next-steps.md").write_text(
        _next_steps_md(category, decision, action, signals), encoding="utf-8")
    files.append("suggested-next-steps.md")
    (out_dir / "README.md").write_text(
        _readme_md(category, decision, action), encoding="utf-8")
    files.append("README.md")
    return HandoffResult(directory=out_dir, files=tuple(sorted(files)))


def _next_steps_md(
    category: str, decision: str, action: str, signals: list[object]
) -> str:
    signal_lines = "\n".join(f"- {s}" for s in signals) or "- (none recorded)"
    return (
        "# Suggested next steps\n\n"
        f"AgentOps recommended **{action}** for a `{category}` task "
        f"(monitor decision: `{decision}`).\n\n"
        "## Early-warning signals\n\n"
        f"{signal_lines}\n\n"
        "## Recommended human actions\n\n"
        "1. Review the early-warning signals above before merging.\n"
        "2. Re-run the task under the recommended guardrail profile.\n"
        "3. If a fallback agent was suggested, evaluate it for this task class.\n"
        "4. Confirm no tests were weakened and no out-of-scope files changed.\n"
    )


def _readme_md(category: str, decision: str, action: str) -> str:
    return (
        "# AgentOps human handoff\n\n"
        f"This package summarizes a `{category}` agent run that AgentOps flagged for human review "
        f"(monitor decision `{decision}`, intervention `{action}`).\n\n"
        "All contents are public-safe: categories, buckets, decisions, reason codes, and hashes "
        "only. No source, diffs, prompts, logs, or file paths are included.\n\n"
        "Verify evidence hashes against the AgentOps proof with:\n\n"
        "```bash\n"
        "codetrials agentops proof verify agentops-proof.json\n"
        "```\n"
    )


def handoff_report_md(
    task: dict[str, object] | None,
    monitor: dict[str, object] | None,
    intervention: dict[str, object] | None,
) -> str:
    category = str((task or {}).get("task_category", "unknown"))
    decision = str((monitor or {}).get("decision", "unknown"))
    action = str((intervention or {}).get("action", "unknown"))
    confidence = str((monitor or {}).get("confidence", "unknown"))
    reason_codes = ", ".join(
        str(c) for c in cast("list[object]", (monitor or {}).get("reason_codes", []))
    ) or "none"
    return (
        "# AgentOps handoff report\n\n"
        f"- Task category: {category}\n"
        f"- Monitor decision: {decision} (confidence {confidence})\n"
        f"- Intervention: {action}\n"
        f"- Reason codes: {reason_codes}\n\n"
        "Public-safe summary generated from local fixtures. No production data.\n"
    )
