from __future__ import annotations

from typing import cast

from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.trustops.answers import approve_supported_answers, generate_answers
from codetrials.trustops.buyer import BuyerRequirementProfile, verify_for_buyer
from codetrials.trustops.changes import TrustOpsChangeSignal, attenuate_answers
from codetrials.trustops.evidence_graph import build_evidence_graph, fixture_evidence_for
from codetrials.trustops.exports import (
    records_csv,
    records_json,
    records_markdown,
    trust_center_summary,
)
from codetrials.trustops.privacy import assert_trustops_public_artifact
from codetrials.trustops.questions import classify_question, parse_questions
from codetrials.trustops.records import build_answer_records, verify_answer_record
from codetrials.trustops.requirements import (
    default_registry,
    framework_update_impact,
    requirements_for_framework,
)


def test_question_intake_hashes_without_storing_raw_questions() -> None:
    result = parse_questions(
        """
        - How do you verify delegated authority before tools run?
        - How do you handle prompt injection in generated code?
        - What is your corporate laptop policy?
        """,
        input_format="markdown",
    )
    payload = result.to_public_dict()

    assert result.question_count == 3
    assert result.agent_relevant_count == 2
    assert classify_question("Do you support MCP tool authorization?") == "authorization"
    assert "delegated authority" not in str(payload).lower()
    questions = cast("list[dict[str, object]]", payload["questions"])
    assert questions[0]["input_hash"]


def test_unsupported_binary_like_formats_return_explicit_reason() -> None:
    result = parse_questions("private bytes omitted", input_format="docx")

    assert result.question_count == 0
    assert result.reason_codes == ["TRUSTOPS_UNSUPPORTED_FORMAT"]


def test_requirement_registry_and_framework_impact_are_source_free() -> None:
    registry = default_registry()
    mcp = requirements_for_framework("mcp")
    impact = framework_update_impact(registry.requirements, mcp)

    assert registry.registry_hash
    assert {item.requirement_category for item in mcp} <= {
        "mcp",
        "tool_access",
        "authorization",
        "secrets",
        "monitoring",
    }
    assert impact["removed"]
    assert_trustops_public_artifact(registry.to_public_dict(), source="registry.json")
    assert_trustops_public_artifact(impact, source="impact.json")


def test_evidence_graph_answers_records_buyer_and_exports_are_source_free() -> None:
    registry = default_registry()
    requirements = registry.requirements[:8]
    limited_registry = registry.model_copy(update={"requirements": requirements})
    evidence = fixture_evidence_for(requirements, gap_every=4)
    graph = build_evidence_graph(limited_registry, evidence)
    answers = generate_answers(limited_registry, graph)
    approved = approve_supported_answers(answers, approver_category="security")
    records = build_answer_records(approved)
    receipt = verify_for_buyer(
        review_id="review-001",
        profile=BuyerRequirementProfile(
            profile_id="profile-001",
            required_categories=["agent_identity", "delegated_authority"],
        ),
        records=records,
    )

    assert graph.coverage["absent"] == 2
    assert answers.summary["unsupported"] == 2
    assert records
    assert verify_answer_record(records[0])[0]
    assert receipt.decision_category in {"buyer_supported", "buyer_requires_review"}
    assert trust_center_summary(answers)["artifact"] == "trust_center_summary"
    for document in (records_markdown(records), records_csv(records), records_json(records)):
        assert "reviewer" not in document.lower()
        assert "person@example" not in document
        assert_trustops_public_artifact(document, source="export")


def test_change_signal_can_only_worsen_answer_support() -> None:
    registry = default_registry()
    limited_registry = registry.model_copy(update={"requirements": registry.requirements[:2]})
    graph = build_evidence_graph(
        limited_registry,
        fixture_evidence_for(limited_registry.requirements, gap_every=0),
    )
    answers = generate_answers(limited_registry, graph)
    attenuated, summary = attenuate_answers(
        answers,
        TrustOpsChangeSignal(
            signal_id="signal-001",
            affected_requirement_ids=[limited_registry.requirements[0].requirement_id],
            change_category="evidence_freshness",
            evidence_status="verified",
            freshness_bucket="stale",
            reason_codes=["TRUSTOPS_EVIDENCE_STALE"],
        ),
    )

    assert attenuated.answers[0]["support_status"] == "stale"
    assert summary.affected_answer_count == 1
    assert summary.signature.startswith("fixture:")


def test_trustops_review_flow_cli_commands() -> None:
    runner = CliRunner()

    commands = (
        ["trustops", "framework", "list"],
        ["trustops", "requirements", "list", "--framework", "mcp"],
        ["trustops", "evidence", "fixture"],
        ["trustops", "answers", "fixture", "--approve"],
        ["trustops", "records", "fixture", "--format", "md"],
        ["trustops", "buyer-room", "verify-fixture"],
        ["trustops", "change", "simulate-stale"],
        ["trustops", "export", "trust-center"],
    )
    for command in commands:
        result = runner.invoke(app, command)
        assert result.exit_code == 0, result.output
        assert "person@example" not in result.output
