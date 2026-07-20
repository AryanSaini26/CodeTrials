"""Phase 11: consent-based Agent Risk Data Network."""

from __future__ import annotations

import json

from pydantic import ValidationError

from codetrials.underwriting import (
    CohortPrivacyPolicy,
    SignedContribution,
    build_contribution_consent,
    build_contribution_preview,
    deidentify_contribution,
    evaluate_cohort_privacy,
    generate_aggregate_benchmark_report,
    sign_contribution,
    verify_contribution,
    withdraw_contribution,
)


def test_contribution_consent_records_required_boundaries() -> None:
    consent = build_contribution_consent(
        artifact_categories=["exposure", "incident"],
        commercial_product_eligibility=True,
        retention="retain_deidentified_record_for_configured_period",
    )

    public = consent.to_public_dict()

    assert public["consent_version"] == "4.7-consent-v1"
    assert public["artifact_categories"] == ["exposure", "incident"]
    assert public["withdrawal"] == "exclude_future_aggregates_after_withdrawal"
    prohibited_uses = public["prohibited_uses"]
    assert isinstance(prohibited_uses, list)
    assert "single_participant_report" in prohibited_uses


def test_contribution_preview_lists_exact_outbound_fields() -> None:
    consent = build_contribution_consent(artifact_categories=["exposure", "incident"])
    preview = build_contribution_preview(
        consent=consent,
        payload={
            "exposure": {"autonomy": "supervised"},
            "incident": {"category": "near_miss"},
            "raw_note": "stays local",
            "testing": {"result": "not selected by consent"},
        },
    )

    assert preview.included_fields == ["exposure", "incident"]
    assert preview.excluded_fields == ["raw_note", "testing"]
    assert preview.eligible is True


def test_deidentification_removes_private_fields_and_buckets_sensitive_values() -> None:
    result = deidentify_contribution(
        {
            "name": "private person",
            "email_address": "private@example.invalid",
            "participant_id": "stable-participant",
            "event_date": "2026-07-01",
            "loss_amount": 42_000,
            "industry": "rare-industry",
            "geography_bucket": "tiny-region",
            "cohort": "tiny-cohort",
            "reference": "https://private.example.invalid/agent",
            "exposure": "controlled_external_action",
        },
        rare_categories=["rare-industry"],
        small_geography_buckets=["tiny-region"],
        small_cohort_attributes=["tiny-cohort"],
    )

    public_text = json.dumps(result.to_public_dict(), sort_keys=True)

    assert result.direct_identifier_removed_count == 2
    assert result.stable_identifier_transformed_count == 1
    assert result.exact_date_bucketed_count == 1
    assert result.exact_financial_value_bucketed_count == 1
    assert result.rare_category_suppressed_count == 1
    assert result.small_geography_suppressed_count == 1
    assert result.small_cohort_attribute_suppressed_count == 1
    assert "private person" not in public_text
    assert "private@example.invalid" not in public_text
    assert "stable-participant" not in public_text
    assert "https://private.example.invalid" not in public_text
    assert result.payload["loss_amount"] == "financial_value_bucket_medium"
    assert result.payload["reference"] == "suppressed_private_identifier"


def test_cohort_privacy_blocks_single_participant_and_suppresses_small_cells() -> None:
    policy = CohortPrivacyPolicy(minimum_cohort_size=4, suppress_small_cell_threshold=3)

    unavailable = evaluate_cohort_privacy(
        participant_count=1,
        cell_counts={"common_control_gap": 4, "rare_incident": 1},
        policy=policy,
    )
    available = evaluate_cohort_privacy(
        participant_count=6,
        cell_counts={"common_control_gap": 4, "rare_incident": 1},
        policy=policy,
    )

    assert unavailable.status == "unavailable"
    assert unavailable.unavailable_reason == "single_participant_report_prohibited"
    assert "rare_incident" in unavailable.suppressed_cells
    assert unavailable.selection_bias_warning == "voluntary_contribution_selection_bias_possible"
    assert available.status == "available"
    assert available.suppressed_cells == ["rare_incident"]


def test_contribution_signing_verification_and_withdrawal() -> None:
    consent = build_contribution_consent()
    deidentified = deidentify_contribution({"exposure": "human_reviewed"})
    contribution = sign_contribution(
        consent=consent,
        deidentified=deidentified,
        source_category="exposure",
        provenance="observed",
    )

    assert verify_contribution(contribution)

    tampered = SignedContribution.model_validate(
        contribution.model_copy(update={"signature": "sha256:tampered"}).model_dump()
    )
    assert not verify_contribution(tampered)

    withdrawal = withdraw_contribution(contribution)
    assert withdrawal.exclude_from_future_aggregates is True
    assert withdrawal.withdrawal_status == "recorded"
    assert withdrawal.cannot_reconstruct_after_publication == [
        "already_published_aggregate_cells"
    ]


def test_aggregate_benchmark_report_discloses_privacy_limitations() -> None:
    consent = build_contribution_consent()
    contribution = sign_contribution(
        consent=consent,
        deidentified=deidentify_contribution({"testing": "passed"}),
        source_category="testing",
        provenance="synthetic",
    )

    report = generate_aggregate_benchmark_report(
        report_kind="testing_result_distribution",
        contributions=[contribution] * 5,
        cell_counts={"passed": 5, "failed": 1},
        participant_count=5,
        coverage_dates="quarter_bucket",
    )

    assert report.status == "available"
    assert report.cells == [{"cell": "passed", "count": 5}]
    assert report.sample_size == 5
    assert report.participant_count == 5
    assert report.data_provenance == ["synthetic"]
    assert report.independent_validity_established is False
    assert "small_cell_suppression" in report.suppression_rules
    assert "voluntary_contribution_missing_data_possible" in report.missing_data_limitations


def test_aggregate_report_is_unavailable_below_cohort_threshold() -> None:
    consent = build_contribution_consent()
    contribution = sign_contribution(
        consent=consent,
        deidentified=deidentify_contribution({"covenant": "breached"}),
        source_category="covenant",
        provenance="fixture",
    )

    report = generate_aggregate_benchmark_report(
        report_kind="covenant_breach_categories",
        contributions=[contribution],
        cell_counts={"evidence_freshness": 1},
        participant_count=1,
    )

    assert report.status == "unavailable"
    assert report.cells == []
    assert report.reason_codes == ["UNDERWRITING_CONSENT_MISSING"]


def test_preview_rejects_private_public_key_names() -> None:
    consent = build_contribution_consent()

    try:
        build_contribution_preview(consent=consent, payload={"email": "blocked"})
    except ValidationError as exc:  # pragma: no cover - guards unexpected model errors
        raise AssertionError("privacy rejection should not be a validation error") from exc
    except ValueError as exc:
        assert "raw underwriting/private keys rejected" in str(exc)
    else:  # pragma: no cover
        raise AssertionError("private key preview should be rejected")
