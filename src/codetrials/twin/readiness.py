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
    ("CLI", "src/codetrials/twin/cli.py"),
    ("storage", "src/codetrials/twin/storage.py"),
    ("IR", "src/codetrials/twin/ir"),
    ("types", "src/codetrials/twin/ir/types.py"),
    ("state", "src/codetrials/twin/state"),
    ("snapshots", "src/codetrials/twin/state/snapshots.py"),
    ("participants", "src/codetrials/twin/systems"),
    ("transitions", "src/codetrials/twin/transitions"),
    ("imports", "src/codetrials/twin/imports"),
    ("properties", "src/codetrials/twin/properties"),
    ("assumptions", "src/codetrials/twin/properties/schema.py"),
    ("abstraction", "src/codetrials/twin/abstraction"),
    ("state-space estimation", "src/codetrials/twin/abstraction/estimate.py"),
    ("native exploration", "src/codetrials/twin/exploration"),
    ("TLC", "src/codetrials/twin/backends/tlc.py"),
    ("Apalache", "src/codetrials/twin/backends/apalache.py"),
    ("Alloy", "src/codetrials/twin/backends/alloy.py"),
    ("Z3", "src/codetrials/twin/backends/z3.py"),
    ("Maude experimental", "src/codetrials/twin/backends/maude.py"),
    ("simulation", "src/codetrials/twin/simulation"),
    ("faults", "src/codetrials/twin/faults"),
    ("counterexamples", "src/codetrials/twin/counterexamples"),
    ("minimization", "src/codetrials/twin/counterexamples/minimizer.py"),
    ("guard synthesis", "src/codetrials/twin/synthesis"),
    ("Operational Envelopes", "src/codetrials/twin/envelope"),
    ("execution gates", "src/codetrials/twin/gateway"),
    ("runtime conformance", "src/codetrials/twin/conformance"),
    ("calibration", "src/codetrials/twin/calibration"),
    ("drift", "src/codetrials/twin/conformance/signals.py"),
    ("multi-agent verification", "src/codetrials/twin/multiagent"),
    ("information flow", "src/codetrials/twin/information_flow"),
    ("CI", ".github/workflows/twin-verification.yml"),
    ("conformance", "src/codetrials/twin/assurance/suites.py"),
    ("adversarial", "src/codetrials/twin/assurance/suites.py"),
    ("performance", "src/codetrials/twin/assurance/performance.py"),
    ("reliability", "src/codetrials/twin/assurance/recovery.py"),
    ("API", "src/codetrials/twin/api.py"),
    ("SDKs", "sdk/typescript/src/twin.ts"),
    ("verifier", "src/codetrials/twin/verifier.py"),
    ("frontend", "frontend/app/twin/page.tsx"),
    ("privacy", "src/codetrials/twin/privacy.py"),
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
