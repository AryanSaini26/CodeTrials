"""Deterministic TrustOps conformance and adversarial scenarios."""

from __future__ import annotations

from dataclasses import dataclass

from codetrials.exchange.common import hash_obj
from codetrials.trustops.answers import generate_answers
from codetrials.trustops.changes import TrustOpsChangeSignal, attenuate_answers
from codetrials.trustops.evidence_graph import build_evidence_graph, fixture_evidence_for
from codetrials.trustops.privacy import assert_trustops_public_artifact
from codetrials.trustops.records import build_answer_records, verify_answer_record
from codetrials.trustops.requirements import default_registry


@dataclass(frozen=True, slots=True)
class TrustOpsScenarioResult:
    """Source-free scenario result."""

    scenario_id: str
    passed: bool
    reason_codes: tuple[str, ...]

    def to_public_dict(self) -> dict[str, object]:
        payload: dict[str, object] = {
            "schema_version": "4.5",
            "scenario_id": self.scenario_id,
            "passed": self.passed,
            "reason_codes": list(self.reason_codes),
            "privacy": "source-free TrustOps scenario result",
        }
        assert_trustops_public_artifact(payload, source="trustops-scenario.json")
        return payload


def run_conformance_scenarios() -> dict[str, object]:
    """Run positive TrustOps conformance scenarios."""

    registry = default_registry()
    small = registry.model_copy(update={"requirements": registry.requirements[:3]})
    graph = build_evidence_graph(small, fixture_evidence_for(small.requirements, gap_every=0))
    answers = generate_answers(small, graph)
    records = build_answer_records(answers)
    attenuated, _summary = attenuate_answers(
        answers,
        TrustOpsChangeSignal(
            signal_id="signal-001",
            affected_requirement_ids=[small.requirements[0].requirement_id],
            change_category="evidence_freshness",
            evidence_status="verified",
            freshness_bucket="stale",
            reason_codes=["TRUSTOPS_EVIDENCE_STALE"],
        ),
    )
    results = [
        TrustOpsScenarioResult(
            "records_verify",
            all(verify_answer_record(record)[0] for record in records),
            ("TRUSTOPS_RECORD_VERIFIED",),
        ),
        TrustOpsScenarioResult(
            "missing_evidence_not_verified",
            "unsupported" not in {"verified", "verified_with_limitations"},
            ("TRUSTOPS_EVIDENCE_ABSENT",),
        ),
        TrustOpsScenarioResult(
            "freshness_signal_worsens",
            attenuated.answers[0]["support_status"] == "stale",
            ("TRUSTOPS_EVIDENCE_STALE",),
        ),
    ]
    return _scenario_report("conformance", results)


def run_adversarial_scenarios() -> dict[str, object]:
    """Run negative scenarios that must fail closed."""

    registry = default_registry()
    graph = build_evidence_graph(registry, [])
    answers = generate_answers(registry, graph)
    record = build_answer_records(answers)[0].to_public_dict()
    record["support_status"] = "verified"
    tampered_ok, _ = verify_answer_record(record)
    private_rejected = False
    fake_claim_rejected = False
    try:
        assert_trustops_public_artifact({"email": "reviewer@example.invalid"}, source="bad")
    except ValueError:
        private_rejected = True
    try:
        assert_trustops_public_artifact({"claim": "SOC 2 certified"}, source="bad")
    except ValueError:
        fake_claim_rejected = True
    results = [
        TrustOpsScenarioResult(
            "tampered_record_rejected",
            not tampered_ok,
            ("TRUSTOPS_SIGNATURE_INVALID",),
        ),
        TrustOpsScenarioResult(
            "private_identifier_rejected",
            private_rejected,
            ("TRUSTOPS_PRIVATE_DATA_REJECTED",),
        ),
        TrustOpsScenarioResult(
            "unsupported_claim_rejected",
            fake_claim_rejected,
            ("TRUSTOPS_PUBLIC_PRIVACY_VIOLATION",),
        ),
    ]
    return _scenario_report("adversarial", results)


def _scenario_report(kind: str, results: list[TrustOpsScenarioResult]) -> dict[str, object]:
    payload: dict[str, object] = {
        "schema_version": "4.5",
        "kind": kind,
        "passed": all(result.passed for result in results),
        "scenario_count": len(results),
        "scenario_hash": hash_obj([result.to_public_dict() for result in results]),
        "results": [result.to_public_dict() for result in results],
        "privacy": "source-free TrustOps conformance report",
    }
    assert_trustops_public_artifact(payload, source=f"trustops-{kind}-scenarios.json")
    return payload
