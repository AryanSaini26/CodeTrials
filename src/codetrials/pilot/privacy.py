"""Privacy policy engine for Production Pilot Runtime telemetry."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import cast

import yaml

from codetrials.risk import scan_and_redact

POLICY_VERSION = "2.7"
PROFILES: tuple[str, ...] = ("source-free", "strict", "internal-demo")

_SOURCE_FREE_FORBIDDEN_KEYS: tuple[str, ...] = (
    "source_code",
    "code",
    "raw_diff",
    "diff",
    "patch",
    "raw_prompt",
    "prompt",
    "raw_completion",
    "completion",
    "raw_terminal_output",
    "terminal_output",
    "raw_log",
    "log",
    "path",
    "file_path",
    "repo_name",
    "repository_name",
    "full_name",
    "email",
    "name",
    "url",
    "customer",
    "customer_data",
)

_STRICT_EXTRA_FORBIDDEN_VALUES: tuple[str, ...] = ("unknown_sensitive", "secret_like")
_INTERNAL_DEMO_ALLOWED_KEYS: tuple[str, ...] = ("name",)

_EMAIL = re.compile(r"(?i)\b[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}\b")
_URL = re.compile(r"(?i)\bhttps?://[^\s\"']+")
_FILE_PATH = re.compile(
    r"(?x)"
    r"(^|[\s\"'])"
    r"(?:"
    r"(?:\.{0,2}/)?(?:[\w.-]+/)+[\w.-]+\.[A-Za-z0-9]{1,8}"
    r"|"
    r"[A-Za-z]:\\(?:[^\\/:*?\"<>|\r\n]+\\)+[^\\/:*?\"<>|\r\n]+"
    r")"
)


@dataclass(frozen=True, slots=True)
class PrivacyFinding:
    rule: str
    location: str

    def to_dict(self) -> dict[str, str]:
        return {"rule": self.rule, "location": self.location}


def build_policy(profile: str = "source-free") -> dict[str, object]:
    if profile not in PROFILES:
        raise ValueError(f"unknown privacy profile: {profile}")
    forbidden_keys = list(_SOURCE_FREE_FORBIDDEN_KEYS)
    if profile == "internal-demo":
        forbidden_keys = [
            key for key in forbidden_keys if key not in _INTERNAL_DEMO_ALLOWED_KEYS
        ]
    return {
        "policy_version": POLICY_VERSION,
        "profile": profile,
        "privacy_profile": profile,
        "forbidden_keys": forbidden_keys,
        "forbidden_patterns": [
            "secret_values",
            "emails",
            "urls",
            "file_paths",
        ],
        "strict_forbidden_values": list(_STRICT_EXTRA_FORBIDDEN_VALUES)
        if profile == "strict"
        else [],
        "allow": [
            "categories",
            "buckets",
            "counts",
            "hashes",
            "reason_codes",
            "decision_categories",
        ],
    }


def write_policy(out: Path, profile: str = "source-free") -> dict[str, object]:
    policy = build_policy(profile)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(yaml.safe_dump(policy, sort_keys=True), encoding="utf-8")
    return policy


def load_policy(path: Path) -> dict[str, object]:
    payload_obj: object = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(payload_obj, dict):
        raise ValueError("privacy policy must be a YAML object")
    return cast(dict[str, object], payload_obj)


def validate_policy(policy: dict[str, object]) -> list[str]:
    errors: list[str] = []
    if policy.get("policy_version") != POLICY_VERSION:
        errors.append(f"policy_version must be {POLICY_VERSION}")
    profile = policy.get("profile")
    if profile not in PROFILES:
        errors.append(f"profile must be one of: {', '.join(PROFILES)}")
    if not isinstance(policy.get("forbidden_keys"), list):
        errors.append("forbidden_keys must be a list")
    if not isinstance(policy.get("forbidden_patterns"), list):
        errors.append("forbidden_patterns must be a list")
    if not isinstance(policy.get("allow"), list):
        errors.append("allow must be a list")
    return errors


def _walk(value: object, location: str = "$") -> list[tuple[str, object]]:
    entries = [(location, value)]
    if isinstance(value, dict):
        for key, child in cast(dict[object, object], value).items():
            entries.extend(_walk(child, f"{location}.{key}"))
    elif isinstance(value, list):
        for index, child in enumerate(cast(list[object], value)):
            entries.extend(_walk(child, f"{location}[{index}]"))
    return entries


def _string_values(value: object) -> list[tuple[str, str]]:
    return [
        (location, item)
        for location, item in _walk(value)
        if isinstance(item, str) and item
    ]


def check_telemetry(
    telemetry: dict[str, object],
    policy: dict[str, object],
) -> dict[str, object]:
    errors = validate_policy(policy)
    if errors:
        raise ValueError("; ".join(errors))
    forbidden_keys = {
        str(key).lower()
        for key in cast(list[object], policy.get("forbidden_keys", []))
    }
    strict_values = {
        str(value).lower()
        for value in cast(list[object], policy.get("strict_forbidden_values", []))
    }
    findings: list[PrivacyFinding] = []
    for location, item in _walk(telemetry):
        if isinstance(item, dict):
            for key in cast(dict[object, object], item):
                key_text = str(key).lower()
                if key_text in forbidden_keys or any(
                    key_text.endswith(f"_{forbidden}") for forbidden in forbidden_keys
                ):
                    findings.append(PrivacyFinding("forbidden_key", f"{location}.{key}"))
    text = json.dumps(telemetry, sort_keys=True, default=str)
    if scan_and_redact(text, "pilot-privacy").matches:
        findings.append(PrivacyFinding("secret_values", "$"))
    for location, value in _string_values(telemetry):
        if strict_values and value.lower() in strict_values:
            findings.append(PrivacyFinding("strict_forbidden_value", location))
        if _EMAIL.search(value):
            findings.append(PrivacyFinding("emails", location))
        if _URL.search(value):
            findings.append(PrivacyFinding("urls", location))
        if _FILE_PATH.search(value):
            findings.append(PrivacyFinding("file_paths", location))
    unique_findings = list(
        {(finding.rule, finding.location): finding for finding in findings}.values()
    )
    return {
        "policy_version": policy["policy_version"],
        "profile": policy["profile"],
        "valid": not unique_findings,
        "finding_count": len(unique_findings),
        "findings": [finding.to_dict() for finding in unique_findings],
    }


def check_telemetry_file(telemetry_path: Path, policy_path: Path, out: Path) -> dict[str, object]:
    telemetry_obj: object = json.loads(telemetry_path.read_text(encoding="utf-8"))
    if not isinstance(telemetry_obj, dict):
        raise ValueError("telemetry must be a JSON object")
    result = check_telemetry(cast(dict[str, object], telemetry_obj), load_policy(policy_path))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return result
