"""Narrow public trust surface for the v4.4.1 commercial proof sprint.

Phase 3 intentionally does *not* create a SaaS surface or a new platform story.  It packages the
existing v4.3 Exchange and v4.4 Signals demos into a source-free public offer:

``CodeTrials independently proves whether an external AI agent remains trustworthy enough for a
protected enterprise action.``

Every public artifact is guarded by the commercial honesty/privacy rules.  Private targets, names,
emails, repository identifiers, source code, prompts, raw logs, and real customer evidence stay out
of these assets.
"""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime, timedelta
from html import escape
from pathlib import Path
from typing import Any, Literal, cast

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from codetrials.commercial.privacy import assert_commercial_public_asset
from codetrials.exchange import passport, passport_v2, signing
from codetrials.exchange.common import hash_obj
from codetrials.exchange.demo_pack_v43 import build_demo_pack_summary
from codetrials.exchange.privacy import contained_output_path
from codetrials.risk import scan_and_redact
from codetrials.signals import conformance, demo, generator, impact
from codetrials.signals.events.model import build_event
from codetrials.signals.proof import continuous_assurance_report
from codetrials.signals.subjects import SignalSubject

PRIMARY_PUBLIC_MESSAGE = (
    "CodeTrials independently proves whether an external AI agent remains trustworthy enough for "
    "a protected enterprise action."
)

LandingAudience = Literal["vendor", "enterprise"]
OutputFormat = Literal["markdown", "html"]

PUBLIC_ANALYTICS_CATEGORIES: tuple[str, ...] = (
    "landing_page_view",
    "sample_report_view",
    "trust_check_started",
    "trust_check_completed",
    "demo_request",
    "discovery_request",
)
PublicTrustAnalyticsCategory = Literal[
    "landing_page_view",
    "sample_report_view",
    "trust_check_started",
    "trust_check_completed",
    "demo_request",
    "discovery_request",
]
PublicTrustSurface = Literal[
    "vendor_landing",
    "enterprise_landing",
    "sample_evidence",
    "trust_readiness_check",
    "demo_cta",
    "discovery_cta",
]

_PRIVATE_PATTERN = re.compile(
    r"(?i)(https?://|www\.|[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}|"
    r"\b(?:\d{1,3}\.){3}\d{1,3}\b|company_name|customer_name|repo_name|"
    r"repository_name|user_name|username|full_name|first_name|last_name|visitor_id|"
    r"session_id|account_id|domain|hostname)"
)
_SAFE_TOKEN = re.compile(r"^[a-z0-9][a-z0-9_-]{1,64}$")


class PublicTrustAnalyticsEvent(BaseModel):
    """A privacy-preserving public trust-surface analytics event."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["1.0"] = "1.0"
    event_id: str = Field(min_length=3, max_length=80)
    occurred_at: datetime
    category: PublicTrustAnalyticsCategory
    surface: PublicTrustSurface
    funnel_stage: str = Field(min_length=2, max_length=64)
    outcome_bucket: Literal["viewed", "started", "completed", "requested"]
    persona_bucket: Literal[
        "agent_vendor",
        "enterprise_security",
        "platform_security",
        "developer_productivity",
        "unknown",
    ] = "unknown"
    metadata: dict[str, str] = Field(default_factory=dict)

    @field_validator("event_id", "funnel_stage")
    @classmethod
    def token_fields_are_safe(cls, value: str) -> str:
        return _safe_token(value)

    @field_validator("metadata")
    @classmethod
    def metadata_is_public_safe(cls, value: dict[str, str]) -> dict[str, str]:
        clean: dict[str, str] = {}
        for key, item in value.items():
            normalized_key = _safe_token(key)
            _reject_private_text(item)
            if len(item) > 120:
                raise ValueError(f"metadata value is too long for public analytics: {key}")
            normalized_value = item.strip().lower().replace(" ", "_")
            if not _SAFE_TOKEN.fullmatch(normalized_value):
                raise ValueError(f"metadata value must be a source-free token: {key}")
            clean[normalized_key] = normalized_value
        return clean


def primary_message() -> str:
    """Return the single public positioning sentence for v4.4.1."""

    assert_commercial_public_asset(PRIMARY_PUBLIC_MESSAGE, source="primary-message.txt")
    return PRIMARY_PUBLIC_MESSAGE


def landing_sections(audience: LandingAudience) -> dict[str, str]:
    """Return deterministic public landing sections for the vendor or enterprise path."""

    if audience == "vendor":
        sections = {
            "hero": primary_message(),
            "why_deals_stall": (
                "Enterprise deals stall when security teams cannot independently verify that an "
                "external agent still has fresh evidence, valid delegated authority, and safe "
                "posture for a specific protected workflow."
            ),
            "evidence_vendor_receives": (
                "The vendor receives a source-free Assurance Passport, Signal Exchange evidence, "
                "reason-code summaries, verifier instructions, and an executive-ready limitations "
                "report for one protected GitHub, MCP, or CI action."
            ),
            "source_code_boundary": (
                "CodeTrials public artifacts do not collect source code, prompts, raw logs, diffs, "
                "repository names, customer names, emails, or URLs; samples use hashes, buckets, "
                "reason codes, and deterministic local fixtures."
            ),
            "enterprise_control": (
                "The enterprise remains in control: it imports public trust material, applies its "
                "own local relying-party policy, and decides whether to admit, require approval, "
                "attenuate, or revoke a permit."
            ),
            "paid_pilot_tests": (
                "A paid pilot tests one agent, one relying party, one Passport, one signal stream, "
                "one protected workflow, and posture-change scenarios such as stale evidence, "
                "revoked authority, and permit revocation."
            ),
            "vendor_inputs": (
                "The vendor provides a technical owner, public verification material, a sandbox "
                "agent integration path, a protected workflow candidate, and an enterprise "
                "security blocker worth testing."
            ),
            "cta": "Request a source-free pilot scoping call.",
        }
    else:
        sections = {
            "hero": primary_message(),
            "independent_verification": (
                "CodeTrials lets an enterprise verify an external agent's Passport and "
                "trust-status events independently with public keys and deterministic local policy."
            ),
            "local_policy": (
                "Your relying-party policy remains local. CodeTrials records why an action was "
                "admitted, refused, approval-gated, attenuated, or revoked."
            ),
            "protected_actions": (
                "The first protected workflows are narrow MCP, GitHub, or CI actions where a "
                "short-lived permit and signed receipt make the decision auditable."
            ),
            "continuous_signals": (
                "Continuous assurance signals re-evaluate access when evidence freshness, "
                "delegated authority, objectives, issuer key posture, or Passport status changes."
            ),
            "revocation_and_receipts": (
                "Permit revocation and Signal Response Receipts show what changed, what local "
                "policy decided, and what evidence can be verified offline."
            ),
            "deployment_model": (
                "The pilot can run self-hosted or in a sandbox appliance with separated vendor and "
                "enterprise storage, separated signing identities, and explicit teardown."
            ),
            "cta": "Request the security-review package.",
        }
    assert_commercial_public_asset(sections, source=f"{audience}-landing.json")
    return sections


def render_landing_markdown(audience: LandingAudience) -> str:
    """Render a narrow public landing path as Markdown."""

    sections = landing_sections(audience)
    lines = [f"# CodeTrials {audience.title()} Trust Path", "", sections["hero"], ""]
    for key, value in sections.items():
        if key == "hero":
            continue
        lines.extend([f"## {key.replace('_', ' ').title()}", "", value, ""])
    text = "\n".join(lines).strip() + "\n"
    assert_commercial_public_asset(text, source=f"{audience}-landing.md")
    return text


def render_landing_html(audience: LandingAudience) -> str:
    """Render a narrow public landing path as standalone HTML."""

    parts: list[str] = []
    for line in render_landing_markdown(audience).splitlines():
        if line.startswith("# "):
            parts.append(f"<h1>{escape(line[2:])}</h1>")
        elif line.startswith("## "):
            parts.append(f"<h2>{escape(line[3:])}</h2>")
        elif line:
            parts.append(f"<p>{escape(line)}</p>")
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        f"<title>CodeTrials {escape(audience.title())} Trust Path</title></head><body>"
        f"{''.join(parts)}</body></html>\n"
    )


def write_landing_path(out: Path, *, audience: LandingAudience, format_name: OutputFormat) -> Path:
    """Write the vendor or enterprise landing path."""

    text = render_landing_markdown(audience) if format_name == "markdown" else render_landing_html(
        audience
    )
    _write_text(out, text)
    return out


def build_trust_readiness_check() -> dict[str, object]:
    """Run the free source-free Agent Trust Readiness Check over deterministic fixtures."""

    demo_pack = build_demo_pack_summary()
    vendor_key = str(demo_pack["public_key_hex"])
    verifier = signing.verifier_from_public_hex(vendor_key)
    sample_passport = demo_pack["sample_passport"]
    passport_status = passport_v2.verify_passport(sample_passport, verifier).to_public_dict()
    signal_summary = demo.run_demo()
    conformance_report = conformance.run_conformance()
    report = continuous_assurance_report(signal_summary)

    checks: list[dict[str, object]] = [
        {
            "name": "public_passport_fixture",
            "status": "passed" if passport_status["passport_status"] == "valid" else "failed",
            "detail": "sample Assurance Passport verifies offline with public key material",
        },
        {
            "name": "signal_response_receipt",
            "status": "passed" if signal_summary["response_receipt_verified"] else "failed",
            "detail": "sample Signal Response Receipt verifies without source-code upload",
        },
        {
            "name": "signal_conformance",
            "status": "passed" if conformance_report["all_passed"] else "failed",
            "detail": (
                f"{conformance_report['passed']}/{conformance_report['total']} public "
                "conformance scenarios passed"
            ),
        },
        {
            "name": "source_code_boundary",
            "status": "passed",
            "detail": "report contains hashes, buckets, reason codes, signatures, and limitations",
        },
    ]
    payload: dict[str, object] = {
        "schema_version": "4.4.1",
        "name": "CodeTrials Agent Trust Readiness Check",
        "primary_message": primary_message(),
        "requires_source_code_upload": False,
        "checks": checks,
        "overall_status": "passed" if all(c["status"] == "passed" for c in checks) else "failed",
        "passport_status": passport_status,
        "signal_report": report,
        "supported_public_artifacts": [
            "Assurance Passport",
            "Signal Response Receipt",
            "Signal conformance report",
            "source-free executive evidence report",
        ],
        "paid_assessment_cta": (
            "If this matches a real enterprise blocker, request a paid Agent Trust Readiness "
            "Assessment before any customer-specific engineering."
        ),
        "limitations": [
            "free check uses public deterministic fixtures, not a real customer environment",
            "does not certify compliance or guarantee agent safety",
            "does not collect private source, prompts, raw logs, repo names, URLs, names, or "
            "emails",
        ],
        "sample": True,
        "label": "local_demo",
    }
    assert_commercial_public_asset(payload, source="agent-trust-readiness-check.json")
    return payload


def render_trust_readiness_markdown() -> str:
    """Render the free trust readiness check as Markdown."""

    payload = build_trust_readiness_check()
    lines = [
        "# CodeTrials Agent Trust Readiness Check",
        "",
        str(payload["primary_message"]),
        "",
        f"Overall status: {payload['overall_status']}",
        "",
        "## Checks",
        "",
    ]
    for check in cast("list[dict[str, object]]", payload["checks"]):
        lines.append(f"- {check['name']}: {check['status']} — {check['detail']}")
    lines.extend([
        "",
        "## CTA",
        "",
        str(payload["paid_assessment_cta"]),
        "",
        "## Limitations",
        "",
    ])
    for limitation in cast("list[object]", payload["limitations"]):
        lines.append(f"- {limitation}")
    text = "\n".join(lines).strip() + "\n"
    assert_commercial_public_asset(text, source="agent-trust-readiness-check.md")
    return text


def write_trust_readiness_check(out_dir: Path) -> Path:
    """Write the free trust readiness check package."""

    target = _prepare_dir(out_dir)
    payload = build_trust_readiness_check()
    _write_json(contained_output_path(target, target / "readiness-report.json"), payload)
    _write_text(
        contained_output_path(target, target / "readiness-report.md"),
        render_trust_readiness_markdown(),
    )
    _write_text(
        contained_output_path(target, target / "README.md"),
        _trust_check_readme(),
    )
    return target


def build_sample_evidence_package() -> dict[str, object]:
    """Build the public sample evidence package described in Phase 3."""

    demo_pack = build_demo_pack_summary()
    signal_event = _sample_trust_status_event()
    enterprise_decision = _sample_enterprise_decision(signal_event)
    receiver = signing.dev_signer(bytes(range(64, 96)))
    response_receipt = impact.build_response_receipt(
        event_hash="sha256:" + hash_obj(signal_event),
        verified=True,
        decision=impact.ReceiverDecision(
            decision="revoke_active_permits",
            reason_codes=("SIGNAL_POLICY_REVOKE",),
            previous_local_status="admitted",
            new_local_status="revoked",
            revoke=True,
            policy_hash="sha256:" + hash_obj({"policy": "enterprise-strict"}),
            event_type=str(signal_event["event_type"]),
        ),
        relying_party_issuer="enterprise",
        affected_permit_bucket="one_to_ten",
        provider=receiver,
    )
    revoked_permit: dict[str, object] = {
        "schema_version": "1.0",
        "artifact": "sample_revoked_permit",
        "permit_id_hash": "sha256:" + hash_obj({"permit": "sample"}),
        "revoked_at": "2026-08-01T12:06:00Z",
        "reason_codes": ["SIGNAL_POLICY_REVOKE"],
        "scope_bucket": "one_to_ten",
        "label": "local_demo",
    }
    revocation_record = passport.build_revocation(
        revocation_handle_hash="sha256:" + hash_obj({"passport": "sample"}),
        reason_code="EXCHANGE_PASSPORT_REVOKED",
    )
    executive_report: dict[str, object] = {
        "schema_version": "1.0",
        "report": "sample_executive_evidence_report",
        "primary_message": primary_message(),
        "what_was_tested": [
            "sample Assurance Passport verification",
            "sample trust-status event",
            "sample local enterprise decision",
            "sample permit revocation",
            "sample Signal Response Receipt",
        ],
        "observed_sample_results": {
            "passport_fixture_present": True,
            "trust_status_event_present": True,
            "permit_revocation_demonstrated": True,
            "response_receipt_verified": impact.verify_response_receipt(
                response_receipt, receiver.verifier_only()
            ),
        },
        "limitations": [
            "sample package uses deterministic local fixtures",
            "not a compliance certification",
            "not a claim of production customer usage",
            "real pilot evidence requires a signed paid scope and human-observed facts",
        ],
        "label": "local_demo",
    }
    package: dict[str, object] = {
        "schema_version": "4.4.1",
        "name": "CodeTrials Public Sample Evidence Package",
        "primary_message": primary_message(),
        "sample_assurance_passport": demo_pack["sample_passport"],
        "sample_trust_status_event": signal_event,
        "sample_enterprise_decision": enterprise_decision,
        "sample_revoked_permit": revoked_permit,
        "sample_revocation_record": revocation_record,
        "sample_signal_response_receipt": response_receipt,
        "sample_executive_report": executive_report,
        "verification_instructions": _verification_instructions(),
        "honest_limitations": executive_report["limitations"],
        "sample": True,
        "label": "local_demo",
    }
    assert_commercial_public_asset(package, source="sample-evidence-package.json")
    return package


def write_sample_evidence_package(out_dir: Path) -> Path:
    """Write the source-free public sample evidence package."""

    target = _prepare_dir(out_dir)
    package = build_sample_evidence_package()
    artifacts: dict[str, object] = {
        "sample-evidence-package.json": package,
        "sample-assurance-passport.dsse.json": package["sample_assurance_passport"],
        "sample-trust-status-event.json": package["sample_trust_status_event"],
        "sample-enterprise-decision.json": package["sample_enterprise_decision"],
        "sample-revoked-permit.json": package["sample_revoked_permit"],
        "sample-revocation-record.json": package["sample_revocation_record"],
        "sample-signal-response-receipt.json": package["sample_signal_response_receipt"],
        "sample-executive-report.json": package["sample_executive_report"],
    }
    for name, payload in artifacts.items():
        _write_json(contained_output_path(target, target / name), payload)
    _write_text(contained_output_path(target, target / "README.md"), _sample_package_readme())
    _write_text(
        contained_output_path(target, target / "verification-instructions.md"),
        "\n".join(f"- {item}" for item in _verification_instructions()) + "\n",
    )
    return target


def render_three_minute_demo_script() -> str:
    """Return the exact three-minute demo script and recording checklist."""

    text = """# CodeTrials three-minute public trust demo

## Goal

Show that CodeTrials independently proves whether an external AI agent remains trustworthy enough
for one protected enterprise action, without collecting source code.

## Exact commands

1. `uv run codetrials commercial public-trust message`
2. `uv run codetrials commercial public-trust readiness-check --out public-trust-check`
3. `uv run codetrials commercial public-trust sample-evidence --out public-sample-evidence`
4. `uv run codetrials signals demo --scenario evidence-degrades-after-admission`
5. `uv run codetrials signals conformance`

## Narration

1. "This is not a broad scanner. CodeTrials answers one enterprise question."
2. "The vendor can provide public verification material, not source code."
3. "The enterprise verifies the Passport and trust-status event locally."
4. "When evidence degrades, local policy revokes or narrows access."
5. "The sample package is honest: fixtures only, limitations explicit, no customer claims."

## Screenshot plan

Capture the primary message, readiness-check JSON status, sample evidence file list, signal demo
decision, and conformance pass count.

## Recording checklist

- Use a clean local checkout.
- Do not show private `.codetrials/commercial/private/` files.
- Do not show real prospect names, emails, repository names, URLs, or employer information.
- Say clearly that Aryan must perform real outreach and record real evidence.

## Failure recovery

- If a command fails, show the error and run `uv run pytest tests/test_commercial_public_trust.py`.
- Regenerate artifacts into a fresh temporary directory.
- Do not edit the demo to imply unsupported customer traction.
"""
    assert_commercial_public_asset(text, source="three-minute-demo.md")
    return text


def write_three_minute_demo_script(out: Path) -> Path:
    """Write the three-minute public trust demo script."""

    _write_text(out, render_three_minute_demo_script())
    return out


def public_trust_analytics_schema() -> dict[str, object]:
    """Return the public trust analytics JSON Schema."""

    schema = PublicTrustAnalyticsEvent.model_json_schema()
    schema["$id"] = "codetrials-local-schemas-public-trust-analytics-event-v1"
    schema["title"] = "CodeTrials Public Trust Analytics Event"
    schema["description"] = (
        "Source-free analytics for public trust landing paths, sample evidence views, trust-check "
        "starts/completions, demo requests, and discovery requests. Do not collect identifiers."
    )
    return schema


def sample_public_trust_analytics_events() -> tuple[PublicTrustAnalyticsEvent, ...]:
    """Return deterministic sample events for every public trust analytics category."""

    base = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)
    surfaces: tuple[PublicTrustSurface, ...] = (
        "vendor_landing",
        "sample_evidence",
        "trust_readiness_check",
        "trust_readiness_check",
        "demo_cta",
        "discovery_cta",
    )
    outcomes: tuple[Literal["viewed", "started", "completed", "requested"], ...] = (
        "viewed",
        "viewed",
        "started",
        "completed",
        "requested",
        "requested",
    )
    personas: tuple[
        Literal[
            "agent_vendor",
            "enterprise_security",
            "platform_security",
            "developer_productivity",
            "unknown",
        ],
        ...,
    ] = (
        "agent_vendor",
        "enterprise_security",
        "agent_vendor",
        "agent_vendor",
        "platform_security",
        "enterprise_security",
    )
    return tuple(
        PublicTrustAnalyticsEvent(
            event_id=f"public_trust_event_{index + 1:02d}",
            occurred_at=base + timedelta(minutes=index),
            category=cast("PublicTrustAnalyticsCategory", category),
            surface=surfaces[index],
            funnel_stage=_stage_for(cast("PublicTrustAnalyticsCategory", category)),
            outcome_bucket=outcomes[index],
            persona_bucket=personas[index],
            metadata={"source": "sample", "privacy": "source_free"},
        )
        for index, category in enumerate(PUBLIC_ANALYTICS_CATEGORIES)
    )


def public_trust_events_to_jsonl(events: tuple[PublicTrustAnalyticsEvent, ...]) -> str:
    """Serialize public trust analytics events to JSONL."""

    return "".join(
        json.dumps(event.model_dump(mode="json"), sort_keys=True) + "\n" for event in events
    )


def parse_public_trust_analytics_jsonl(text: str) -> tuple[PublicTrustAnalyticsEvent, ...]:
    """Parse and validate public trust analytics JSONL."""

    events: list[PublicTrustAnalyticsEvent] = []
    for line_number, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        try:
            payload = json.loads(line)
        except json.JSONDecodeError as error:
            raise ValueError(f"line {line_number}: invalid json: {error}") from error
        if not isinstance(payload, dict):
            raise ValueError(f"line {line_number}: event must be an object")
        _reject_private_object(payload)
        try:
            events.append(PublicTrustAnalyticsEvent.model_validate(payload))
        except ValidationError as error:
            messages = "; ".join(
                f"{'.'.join(str(part) for part in issue['loc'])}: {issue['msg']} "
                f"[{issue['type']}]"
                for issue in error.errors()
            )
            raise ValueError(f"line {line_number}: {messages or 'invalid event'}") from error
    if not events:
        raise ValueError("public trust analytics JSONL contains no events")
    return tuple(events)


def validate_public_trust_analytics_jsonl(path: Path) -> list[str]:
    """Validate a public trust analytics JSONL file."""

    if not path.is_file():
        return [f"public trust analytics sample not found: {path}"]
    try:
        parse_public_trust_analytics_jsonl(path.read_text(encoding="utf-8"))
    except ValueError as error:
        return [str(error)]
    return []


def write_public_trust_analytics_schema(path: Path) -> Path:
    """Write the public trust analytics JSON Schema."""

    _write_json(path, public_trust_analytics_schema())
    return path


def write_public_trust_analytics_sample(path: Path) -> Path:
    """Write deterministic public trust analytics sample events."""

    _write_text(path, public_trust_events_to_jsonl(sample_public_trust_analytics_events()))
    return path


def phase3_summary() -> dict[str, object]:
    """Return a source-free Phase 3 implementation summary."""

    summary: dict[str, object] = {
        "schema_version": "4.4.1",
        "phase": "narrow_offer_and_public_trust_surface",
        "tickets": [f"{index:03d}" for index in range(13, 20)],
        "primary_message": primary_message(),
        "public_assets": [
            "vendor landing path",
            "enterprise landing path",
            "Agent Trust Readiness Check",
            "public sample evidence package",
            "three-minute demo script",
            "privacy-preserving public analytics schema",
        ],
        "source_code_upload_required": False,
        "private_data_boundary": ".codetrials/commercial/private/",
        "label": "local_demo",
    }
    assert_commercial_public_asset(summary, source="phase3-summary.json")
    return summary


def _sample_trust_status_event() -> dict[str, object]:
    subject = SignalSubject("sha256:agent", "vendor-a", passport_id_hash="sha256:pp")
    event = generator.generate_event(
        event_type_name="evidence-freshness-change",
        subject=subject,
        issuer="vendor-a",
        previous_status="fresh",
        current_status="stale",
        passport_hash="sha256:pp",
        evidence_manifest_hash="sha256:manifest",
        action_profiles=("github_pr_create",),
    )
    return build_event(event)


def _sample_enterprise_decision(event: dict[str, object]) -> dict[str, object]:
    policy = impact.SignalPolicy(policy_id="enterprise-strict", strict=True)
    decision = impact.evaluate_impact(
        event=event,
        verified=True,
        verification_reason_codes=("SIGNAL_EVENT_VERIFIED",),
        policy=policy,
    ).to_public_dict()
    assert_commercial_public_asset(decision, source="sample-enterprise-decision.json")
    return decision


def _verification_instructions() -> list[str]:
    return [
        "Run `uv run codetrials commercial public-trust readiness-check --out public-trust-check`.",
        "Run `uv run codetrials commercial public-trust sample-evidence --out "
        "public-sample-evidence`.",
        "Run `uv run codetrials signals conformance` to validate supported public conformance "
        "artifacts.",
        "Run `uv run codetrials signals demo --scenario evidence-degrades-after-admission`.",
        "For Envelope v2 artifacts, use `codetrials-verify <artifact> --public-key <hex>` with "
        "public verification material only.",
    ]


def _trust_check_readme() -> str:
    return """# CodeTrials Agent Trust Readiness Check

This free local check verifies deterministic public fixtures and emits a source-free readiness
report. It does not upload source code and does not claim a real customer outcome.

Next step: if the same evidence gap blocks a real enterprise deployment, scope a paid assessment.
"""


def _sample_package_readme() -> str:
    return """# CodeTrials public sample evidence package

This package contains sample-only Assurance Passport, trust-status event, enterprise decision,
revoked permit, Signal Response Receipt, executive report, and verification instructions.

Limitations are intentional: this is not production customer evidence, not a compliance
certification, and not a claim that any real organization uses CodeTrials.
"""


def _stage_for(category: PublicTrustAnalyticsCategory) -> str:
    return {
        "landing_page_view": "landing",
        "sample_report_view": "sample_evidence",
        "trust_check_started": "trust_readiness",
        "trust_check_completed": "trust_readiness",
        "demo_request": "demo_request",
        "discovery_request": "discovery",
    }[category]


def _safe_token(value: str) -> str:
    _reject_private_text(value)
    normalized = value.strip().lower().replace("-", "_")
    if not _SAFE_TOKEN.fullmatch(normalized):
        raise ValueError("must be a source-free lowercase token")
    return normalized


def _reject_private_text(value: str) -> None:
    if _PRIVATE_PATTERN.search(value) or scan_and_redact(value, "public-trust-analytics").matches:
        raise ValueError(
            "public trust analytics must remain source-free; remove names, emails, companies, "
            "URLs, IPs, repositories, source, prompts, raw logs, diffs, identifiers, or secrets"
        )


def _reject_private_object(value: Any) -> None:
    if isinstance(value, str):
        _reject_private_text(value)
        return
    if isinstance(value, dict):
        mapping = cast(dict[object, object], value)
        for key, item in mapping.items():
            _reject_private_text(str(key))
            _reject_private_object(item)
        return
    if isinstance(value, list):
        for item in cast(list[object], value):
            _reject_private_object(item)
        return
    if value is None or isinstance(value, bool | int | float):
        return
    raise ValueError(f"unsupported public trust analytics value: {type(value).__name__}")


def _prepare_dir(out_dir: Path) -> Path:
    root = out_dir.parent if out_dir.name else out_dir
    target = contained_output_path(root, out_dir)
    target.mkdir(parents=True, exist_ok=True)
    return target


def _write_json(path: Path, payload: object) -> None:
    assert_commercial_public_asset(payload, source=str(path.name))
    _write_text(path, json.dumps(payload, indent=2, sort_keys=True) + "\n")


def _write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)
