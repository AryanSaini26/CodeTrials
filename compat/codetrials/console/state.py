"""Console state builder (Phase 5).

Builds one unified, source-free console state from whatever ``.codetrials/<area>/latest`` artifacts
exist. Missing optional systems become warnings, not hard failures. Every field is public-safe; the
state is guarded by ``find_forbidden_keys`` before it is returned.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from codetrials.console import evidence as evidence_mod
from codetrials.console import incidents as incidents_mod
from codetrials.console import sessions as sessions_mod
from codetrials.console import setup as setup_mod
from codetrials.console import trust as trust_mod
from codetrials.console.common import find_forbidden_keys
from codetrials.console.schema import SCHEMA_VERSION

Artifacts = dict[str, dict[str, object]]

# area -> filenames to load from ``.codetrials/<area>/latest``.
_AREA_FILES: dict[str, tuple[str, ...]] = {
    "sensor": (
        "sensor-privacy-policy.yaml", "github-events.json", "mcp-events.json", "ci-events.json",
        "privacy-check.json", "sensor-event-store.jsonl", "otel-export.json", "replay-result.json",
        "gateway-sensor-feed.json", "adr-sensor-feed.json", "trust-sensor-feed.json",
        "sensor-proof.json"),
    "pilot": ("pilot-proof.json", "pilot-health.json"),
    "adr": ("agent-sessions.json", "adr-incidents.json", "response-plan.json",
            "response-result.json", "correlation-graph.json", "adr-proof.json"),
    "trust": ("trust-score.json", "gap-analysis.json", "framework-map.json",
              "governance-inventory.json", "evidence-freshness.json", "questionnaire-answers.md",
              "trust-center.html", "trust-oscal.json", "trust-proof.json"),
    "gateway": ("call-decision.json", "dataflow.json", "gateway-proof.json"),
    "redteam": ("security-score.json", "redteam-proof.json"),
    "enterprise": ("integrations.json", "github-app-manifest.json", "enterprise-proof.json"),
    "readiness": (),
}


def _load_file(path: Path) -> object | None:
    if not path.is_file():
        return None
    if path.suffix in (".yaml", ".yml", ".jsonl", ".md", ".html"):
        return path.read_text(encoding="utf-8")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None


def load_area_files(base: Path) -> tuple[Artifacts, list[str]]:
    """Load known artifacts from a ``.codetrials`` directory. Returns (files, warnings)."""
    area_files: Artifacts = {}
    warnings: list[str] = []
    for area, filenames in _AREA_FILES.items():
        area_dir = base / area / "latest"
        if area == "readiness":
            area_dir = base / "readiness"
        if not area_dir.is_dir():
            warnings.append(f"{area} artifacts missing")
            continue
        loaded: dict[str, object] = {}
        if filenames:
            for filename in filenames:
                value = _load_file(area_dir / filename)
                if value is not None:
                    loaded[filename] = value
        else:
            loaded["present"] = True
        if loaded:
            area_files[area] = loaded
    return area_files, warnings


def build_state(
    base: Path, *, config_text: str | None = None, scenario: str | None = None,
    mode: str = "local",
) -> dict[str, object]:
    """Build the unified console state from ``.codetrials`` artifacts under ``base``."""
    from codetrials.console.config import parse_config

    settings = parse_config(config_text)
    area_files, warnings = load_area_files(base)
    return assemble_state(
        area_files, warnings=warnings, mode=mode, scenario=scenario, settings=settings,
        reports=_report_links(base))


def assemble_state(
    area_files: Artifacts, *, warnings: list[str], mode: str, scenario: str | None,
    settings: dict[str, object], reports: list[dict[str, object]] | None = None,
) -> dict[str, object]:
    """Assemble a console state from already-loaded area artifacts (disk or in-memory)."""
    from codetrials.console.actions import recommend_actions

    setup = setup_mod.build_setup(area_files)
    sessions = sessions_mod.build_sessions(
        area_files, limit=int(cast("int", settings.get("max_sessions", 25))))
    incidents = incidents_mod.build_incidents(
        area_files, limit=int(cast("int", settings.get("max_incidents", 25))))
    trust = trust_mod.build_trust(area_files)
    evidence = evidence_mod.build_evidence(area_files)
    proofs = evidence_mod.verify_linked_proofs(area_files)

    privacy = {
        "profile": str(settings.get("privacy_profile", "source_free")),
        "show_only_public_safe_fields": True,
        "warnings": warnings,
    }
    state: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "generated_at": datetime.now(UTC).isoformat(),
        "mode": mode,
        "setup": setup,
        "sessions": sessions,
        "incidents": incidents,
        "trust": trust,
        "evidence": evidence,
        "reports": reports or [],
        "recommended_next_actions": [],
        "privacy": privacy,
        "proofs": proofs,
        "scenario": scenario or str(settings.get("default_scenario", "")),
    }
    state["recommended_next_actions"] = recommend_actions(state)

    # Enforce the source-free boundary before returning.
    forbidden = find_forbidden_keys(state)
    if forbidden:
        state = _redact(state, forbidden)
    return state


def _report_links(base: Path) -> list[dict[str, object]]:
    links: list[dict[str, object]] = []
    for area, name in (
        ("sensor", "sensor-report.html"), ("adr", "adr-report.html"),
        ("trust", "trust-report.html")):
        if (base / area / "latest" / name).is_file():
            links.append({"area": area, "report": name, "status": "available"})
    return links


def _redact(state: dict[str, object], forbidden: list[str]) -> dict[str, object]:
    # Defensive: drop any offending top-level key rather than emit forbidden content.
    return {key: value for key, value in state.items() if key not in set(forbidden)}
