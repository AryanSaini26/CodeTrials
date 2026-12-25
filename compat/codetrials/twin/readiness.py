"""Technical and human-commercial readiness for Operational Twin v5.0."""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, cast

TwinReadinessState = Literal[
    "technically_incomplete",
    "fixture_research",
    "verification_offer_ready",
    "qualified_verification_pilot",
    "paid_verification_pilot",
    "live_verification_pilot",
    "annual_integration_proposed",
    "commercially_proven",
    "commercial_validation_failed",
]


@dataclass(frozen=True, slots=True)
class TwinReadinessCheck:
    name: str
    status: Literal["ok", "warn", "fail"]
    detail: str
    required: bool = True

    def to_public_dict(self) -> dict[str, object]:
        return {
            "name": self.name,
            "status": self.status,
            "detail": self.detail,
            "required": self.required,
        }


_TECHNICAL_PATHS: tuple[tuple[str, str], ...] = (
    ("integration", "docs/v5.0/integration-map.md"),
    ("CLI", "compat/codetrials/twin/cli.py"),
    ("storage", "compat/codetrials/twin/storage.py"),
    ("IR", "compat/codetrials/twin/ir"),
    ("types", "compat/codetrials/twin/ir/types.py"),
    ("state", "compat/codetrials/twin/state"),
    ("snapshots", "compat/codetrials/twin/state/snapshots.py"),
    ("participants", "compat/codetrials/twin/systems"),
    ("transitions", "compat/codetrials/twin/transitions"),
    ("imports", "compat/codetrials/twin/imports"),
    ("properties", "compat/codetrials/twin/properties"),
    ("assumptions", "compat/codetrials/twin/properties/schema.py"),
    ("abstraction", "compat/codetrials/twin/abstraction"),
    ("state-space estimation", "compat/codetrials/twin/abstraction/estimate.py"),
    ("native exploration", "compat/codetrials/twin/exploration"),
    ("TLC", "compat/codetrials/twin/backends/tlc.py"),
    ("Apalache", "compat/codetrials/twin/backends/apalache.py"),
    ("Alloy", "compat/codetrials/twin/backends/alloy.py"),
    ("Z3", "compat/codetrials/twin/backends/z3.py"),
    ("Maude experimental", "compat/codetrials/twin/backends/maude.py"),
    ("simulation", "compat/codetrials/twin/simulation"),
    ("faults", "compat/codetrials/twin/faults"),
    ("counterexamples", "compat/codetrials/twin/counterexamples"),
    ("minimization", "compat/codetrials/twin/counterexamples/minimizer.py"),
    ("guard synthesis", "compat/codetrials/twin/synthesis"),
    ("Operational Envelopes", "compat/codetrials/twin/envelope"),
    ("execution gates", "compat/codetrials/twin/gateway"),
    ("runtime conformance", "compat/codetrials/twin/conformance"),
    ("calibration", "compat/codetrials/twin/calibration"),
    ("drift", "compat/codetrials/twin/conformance/signals.py"),
    ("multi-agent verification", "compat/codetrials/twin/multiagent"),
    ("information flow", "compat/codetrials/twin/information_flow"),
    ("CI", ".github/workflows/twin-verification.yml"),
    ("conformance", "compat/codetrials/twin/assurance/suites.py"),
    ("adversarial", "compat/codetrials/twin/assurance/suites.py"),
    ("performance", "compat/codetrials/twin/assurance/performance.py"),
    ("reliability", "compat/codetrials/twin/assurance/recovery.py"),
    ("API", "compat/codetrials/twin/api.py"),
    ("SDKs", "sdk/typescript/src/twin.ts"),
    ("verifier", "compat/codetrials/twin/verifier.py"),
    ("frontend", "frontend/app/twin/page.tsx"),
    ("privacy", "compat/codetrials/twin/privacy.py"),
    ("documentation", "docs/v5.0/architecture.md"),
)

_COMMERCIAL_DEFAULTS: dict[str, object] = {
    "agent_vendor_interviews": 0,
    "enterprise_platform_or_reliability_interviews": 0,
    "formal_methods_expert_interviews": 0,
    "qualified_workflow": False,
    "qualified_enterprise": False,
    "reviewed_model": False,
    "reviewed_properties": False,
    "signed_pilot_scope": False,
    "payment_commitment": False,
    "pilot_started": False,
    "pilot_completed": False,
    "annual_proposal": False,
    "annual_purchase_decision": False,
    "reference_permission": False,
    "second_qualified_workflow": False,
    "commercial_validation_failed": False,
}


def twin_readiness(repo_root: Path) -> list[TwinReadinessCheck]:
    checks = [
        TwinReadinessCheck(
            name=f"technical: {name}",
            status="ok" if (repo_root / relative).exists() else "fail",
            detail=(
                "implemented"
                if (repo_root / relative).exists()
                else f"missing: {relative}"
            ),
        )
        for name, relative in _TECHNICAL_PATHS
    ]
    state = commercial_state(load_commercial_evidence(repo_root))
    checks.append(
        TwinReadinessCheck(
            name="commercial (human): observed verification pilot evidence",
            status="ok" if state == "commercially_proven" else "warn",
            detail=state,
            required=False,
        )
    )
    return checks


def readiness_summary(checks: list[TwinReadinessCheck]) -> dict[str, int]:
    return {
        status: sum(check.status == status for check in checks)
        for status in ("ok", "warn", "fail")
    }


def overall_status(
    repo_root: Path,
    checks: list[TwinReadinessCheck],
) -> TwinReadinessState:
    if any(check.required and check.status == "fail" for check in checks):
        return "technically_incomplete"
    return commercial_state(load_commercial_evidence(repo_root))


def load_commercial_evidence(repo_root: Path) -> dict[str, object]:
    path = repo_root / ".codetrials/twin/private/commercial-evidence.json"
    evidence = dict(_COMMERCIAL_DEFAULTS)
    if not path.is_file() or path.is_symlink():
        return evidence
    try:
        loaded: object = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return evidence
    if not isinstance(loaded, dict):
        return evidence
    incoming = cast("dict[str, object]", loaded)
    for key, default in _COMMERCIAL_DEFAULTS.items():
        value = incoming.get(key, default)
        if isinstance(default, bool) and isinstance(value, bool):
            evidence[key] = value
        elif (
            isinstance(default, int)
            and isinstance(value, int)
            and not isinstance(value, bool)
        ):
            evidence[key] = max(0, value)
    return evidence


def commercial_state(evidence: Mapping[str, object]) -> TwinReadinessState:
    if evidence["commercial_validation_failed"] is True:
        return "commercial_validation_failed"
    if all(
        evidence[key] is True
        for key in (
            "pilot_completed",
            "annual_purchase_decision",
            "reference_permission",
            "second_qualified_workflow",
        )
    ):
        return "commercially_proven"
    if evidence["annual_proposal"] is True:
        return "annual_integration_proposed"
    if evidence["pilot_started"] is True:
        return "live_verification_pilot"
    if (
        evidence["signed_pilot_scope"] is True
        and evidence["payment_commitment"] is True
    ):
        return "paid_verification_pilot"
    if all(
        evidence[key] is True
        for key in (
            "qualified_workflow",
            "qualified_enterprise",
            "reviewed_model",
            "reviewed_properties",
        )
    ):
        return "qualified_verification_pilot"
    if (
        int(cast("int", evidence["agent_vendor_interviews"])) >= 5
        and int(
            cast(
                "int",
                evidence["enterprise_platform_or_reliability_interviews"],
            )
        )
        >= 5
        and int(cast("int", evidence["formal_methods_expert_interviews"])) >= 3
    ):
        return "verification_offer_ready"
    return "fixture_research"
