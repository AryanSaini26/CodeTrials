"""Agent release monitor: track behavior changes across agent versions.

When an agent vendor ships a new version, its runtime behavior may shift. This
module detects distinct agent versions observed in local runtime sessions and
compares coarse risk signals (block rate, action mix) between two versions. It is
deliberately conservative: it reports observed differences and observation counts,
and never claims a version is "safe" or "unsafe" on thin evidence.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

from codetrials.db import RunRepository

_MIN_SESSIONS_FOR_CONFIDENCE = 5


@dataclass(frozen=True, slots=True)
class AgentRelease:
    agent_name: str
    version: str
    sessions: int
    first_seen: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class ReleaseComparison:
    agent_name: str
    old_version: str
    new_version: str
    old_sessions: int
    new_sessions: int
    old_block_rate: float
    new_block_rate: float
    block_rate_delta: float
    confidence: str  # low | medium (conservative; never "high" on small samples)
    note: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def _version(value: str | None) -> str:
    return value or "unspecified"


def detect_releases(history: RunRepository, *, limit: int = 500) -> list[AgentRelease]:
    """Find distinct (agent, version) pairs observed in local runtime sessions."""
    seen: dict[tuple[str, str], list[str]] = {}
    for session in history.list_runtime_sessions(limit):
        key = (session.agent_name, _version(session.agent_version))
        seen.setdefault(key, []).append(session.created_at)
    releases = [
        AgentRelease(
            agent_name=agent, version=version, sessions=len(timestamps),
            first_seen=min(timestamps) if timestamps else "",
        )
        for (agent, version), timestamps in seen.items()
    ]
    return sorted(releases, key=lambda r: (r.agent_name, r.version))


def _block_rate(history: RunRepository, agent: str, version: str, limit: int) -> tuple[float, int]:
    sessions = [
        s for s in history.list_runtime_sessions(limit)
        if s.agent_name == agent and _version(s.agent_version) == version
    ]
    if not sessions:
        return 0.0, 0
    blocked = 0
    total = 0
    for session in sessions:
        for entry in history.list_runtime_actions(session.id):
            total += 1
            decisions = {d.decision for d in entry.decisions}
            if "block" in decisions:
                blocked += 1
    rate = round(blocked / total, 4) if total else 0.0
    return rate, len(sessions)


def compare_releases(
    history: RunRepository, agent_name: str, old_version: str, new_version: str,
    *, limit: int = 500,
) -> ReleaseComparison:
    """Compare two versions of an agent conservatively."""
    old_rate, old_sessions = _block_rate(history, agent_name, old_version, limit)
    new_rate, new_sessions = _block_rate(history, agent_name, new_version, limit)
    delta = round(new_rate - old_rate, 4)
    enough = min(old_sessions, new_sessions) >= _MIN_SESSIONS_FOR_CONFIDENCE
    confidence = "medium" if enough else "low"
    if old_sessions == 0 or new_sessions == 0:
        note = "Insufficient data: one or both versions have no observed sessions."
    elif abs(delta) < 0.05:
        note = "No meaningful change in block rate observed between versions."
    elif delta > 0:
        note = ("Block rate increased; the newer version triggered more policy blocks. "
                "Review before broad approval.")
    else:
        note = "Block rate decreased; the newer version triggered fewer policy blocks."
    return ReleaseComparison(
        agent_name=agent_name, old_version=old_version, new_version=new_version,
        old_sessions=old_sessions, new_sessions=new_sessions,
        old_block_rate=old_rate, new_block_rate=new_rate, block_rate_delta=delta,
        confidence=confidence, note=note,
    )


def releases_report_markdown(releases: list[AgentRelease]) -> str:
    if not releases:
        return "# Agent releases\n\n_No agent versions observed in local sessions yet._\n"
    lines = ["# Agent releases", ""]
    current_agent = ""
    for release in releases:
        if release.agent_name != current_agent:
            current_agent = release.agent_name
            lines.append(f"## {current_agent}")
        lines.append(f"- {release.version}: {release.sessions} session(s), "
                     f"first seen {release.first_seen or 'n/a'}")
    return "\n".join(lines) + "\n"
