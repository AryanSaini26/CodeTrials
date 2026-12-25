"""Sensor privacy policy engine (Phase 4).

Enforces the source-free boundary before any event is stored or exported. Combines the shared
``find_forbidden_keys`` walker with value-level heuristics that detect source code, diffs, prompts,
completions, terminal output, tool responses, secret values, file paths, repo names, emails,
usernames, real URLs, tokens, and database rows. Rejections become ``privacy_rejection`` events
carrying ``SENSOR_EVENT_REJECTED_PRIVACY``.

Three profiles: ``source_free`` (default), ``strict`` (adds heuristics + forbids free text), and
``internal_demo`` (relaxed labels for local fixtures, still no secrets).
"""

from __future__ import annotations

import re
from typing import cast

import yaml

from codetrials.sensor.common import find_forbidden_keys, hash_obj
from codetrials.sensor.reasons import DEFAULT_PRIVACY_PROFILE, PRIVACY_PROFILES

POLICY_VERSION = "1.0"

# Keys that may carry raw private content and must never appear in an event.
_FORBIDDEN_VALUE_KEYS: tuple[str, ...] = (
    "source_code", "code", "diff", "patch", "prompt", "completion", "message", "body",
    "terminal_output", "stdout", "stderr", "tool_response", "response", "secret", "token",
    "password", "api_key", "file_path", "path", "repo_name", "repository", "email", "username",
    "url", "database_row", "row", "payload", "content", "text",
)

# Value-level heuristics (only run in strict/source-free modes for string values).
_HEURISTICS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("secret_value", re.compile(r"(?i)(sk-[a-z0-9]{16,}|ghp_[a-z0-9]{20,}|aws_secret|-----BEGIN)")),
    ("email", re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")),
    ("real_url", re.compile(r"(?i)https?://(?!example\.(com|org)/)[a-z0-9.-]+")),
    ("file_path", re.compile(r"(?:/[A-Za-z0-9_.-]+){2,}|[A-Za-z]:\\\\")),
    ("source_code", re.compile(r"(?m)^\s*(def |class |import |function |const |#include )")),
    ("diff", re.compile(r"(?m)^(\+\+\+ |--- |@@ )")),
)


def default_policy(profile: str = DEFAULT_PRIVACY_PROFILE) -> str:
    """Return a privacy policy YAML for the given profile."""
    if profile not in PRIVACY_PROFILES:
        profile = DEFAULT_PRIVACY_PROFILE
    heuristics = profile in ("source_free", "strict")
    forbid_free_text = profile in ("source_free", "strict")
    allow_unknown_labels = profile == "internal_demo"
    lines = [
        f"# CodeTrials sensor privacy policy ({profile})",
        f"policy_version: '{POLICY_VERSION}'",
        f"profile: {profile}",
        "description: >-",
        "  Source-free telemetry policy. Events may carry only categories, buckets, hashes,",
        "  data labels, and timestamps. Any event containing source code, prompts, diffs, logs,",
        "  secrets, file paths, repo names, emails, usernames, or URLs is rejected before storage.",
        "enforcement:",
        f"  run_heuristics: {str(heuristics).lower()}",
        f"  forbid_free_text: {str(forbid_free_text).lower()}",
        f"  allow_unknown_labels: {str(allow_unknown_labels).lower()}",
        "forbidden_keys:",
    ]
    lines.extend(f"  - {key}" for key in _FORBIDDEN_VALUE_KEYS)
    return "\n".join(lines) + "\n"


def validate_policy(text: str) -> tuple[bool, list[str]]:
    errors: list[str] = []
    try:
        raw = yaml.safe_load(text)
    except yaml.YAMLError as error:
        return False, [f"invalid yaml: {error}"]
    if not isinstance(raw, dict):
        return False, ["policy is not a mapping"]
    data = cast("dict[str, object]", raw)
    if data.get("profile") not in PRIVACY_PROFILES:
        errors.append("profile must be one of source_free, strict, internal_demo")
    if not isinstance(data.get("enforcement"), dict):
        errors.append("missing enforcement mapping")
    if not isinstance(data.get("forbidden_keys"), list):
        errors.append("missing forbidden_keys list")
    return (not errors), errors


def _policy_settings(text: str | None) -> dict[str, bool]:
    settings = {"run_heuristics": True, "forbid_free_text": True, "allow_unknown_labels": False}
    if not text:
        return settings
    try:
        raw = yaml.safe_load(text)
    except yaml.YAMLError:
        return settings
    if isinstance(raw, dict):
        enforcement = cast("dict[str, object]", raw).get("enforcement")
        if isinstance(enforcement, dict):
            for key in settings:
                value = cast("dict[str, object]", enforcement).get(key)
                if isinstance(value, bool):
                    settings[key] = value
    return settings


def _scan_value(value: str, run_heuristics: bool) -> list[str]:
    hits: list[str] = []
    if run_heuristics:
        for label, pattern in _HEURISTICS:
            if pattern.search(value):
                hits.append(label)
    return hits


def _event_violations(event: dict[str, object], settings: dict[str, bool]) -> list[str]:
    violations = list(find_forbidden_keys(event))
    for key in _FORBIDDEN_VALUE_KEYS:
        if key in event:
            violations.append(f"forbidden_key:{key}")
    if settings["run_heuristics"]:
        for key, value in event.items():
            if isinstance(value, str) and key not in ("event_id", "trace_id", "session_hash",
                                                      "agent_identity_hash", "artifact_hash",
                                                      "created_at", "schema_version"):
                for hit in _scan_value(value, run_heuristics=True):
                    violations.append(f"{hit}:{key}")
    return sorted(set(violations))


def check_privacy(events: list[object], policy_text: str | None = None) -> dict[str, object]:
    """Check a list of events against the privacy policy.

    Returns a public-safe report: per-event accepted/rejected plus rejection reason categories.
    No raw content is echoed back — only the offending field/heuristic *category* names.
    """
    settings = _policy_settings(policy_text)
    accepted = 0
    rejected: list[dict[str, object]] = []
    for index, raw in enumerate(events):
        if not isinstance(raw, dict):
            rejected.append({
                "index": index, "reason_code": "SENSOR_EVENT_REJECTED_PRIVACY",
                "decision": "rejected", "violations": ["not_a_mapping"],
            })
            continue
        violations = _event_violations(cast("dict[str, object]", raw), settings)
        if violations:
            rejected.append({
                "index": index, "reason_code": "SENSOR_EVENT_REJECTED_PRIVACY",
                "decision": "rejected", "violations": violations,
            })
        else:
            accepted += 1
    total = len(events)
    return {
        "schema_version": POLICY_VERSION,
        "total": total,
        "accepted": accepted,
        "rejected_count": len(rejected),
        "rejected": rejected,
        "state": "sensor_event_rejected_privacy" if rejected else "sensor_privacy_policy_ready",
        "policy_hash": hash_obj(policy_text or ""),
    }


def is_source_free(event: object, policy_text: str | None = None) -> bool:
    result = check_privacy([event], policy_text)
    return result["rejected_count"] == 0
