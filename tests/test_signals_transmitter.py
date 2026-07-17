# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false
"""v4.4 Phase 4: transmitter metadata + stream lifecycle."""

from __future__ import annotations

import pytest

from codetrials.signals.privacy import assert_signal_public_artifact
from codetrials.signals.transmitter import streams
from codetrials.signals.transmitter.metadata import (
    TransmitterMetadata,
    assert_safe_endpoint,
    build_metadata,
    validate_metadata,
)

_SUPPORTED = ("passport-revoked", "evidence-freshness-change", "assurance-objective-change")


def test_metadata_is_source_free_and_validated() -> None:
    metadata = build_metadata(TransmitterMetadata(
        issuer="vendor-a", supported_event_types=_SUPPORTED))
    assert "https://" not in str(metadata) and "http://" not in str(metadata)
    ok, errors = validate_metadata(metadata)
    assert ok, errors
    assert_signal_public_artifact(metadata, source="metadata.json")
    # A literal URL is rejected.
    leaky = dict(metadata)
    leaky["jwks_ref"] = "https://vendor.example/jwks.json"
    assert not validate_metadata(leaky)[0]
    # Unknown supported event is rejected.
    bad = dict(metadata)
    bad["supported_event_types"] = ["made-up-event"]
    assert not validate_metadata(bad)[0]


def test_endpoint_safety_blocks_ssrf() -> None:
    # Production requires https.
    with pytest.raises(ValueError):
        assert_safe_endpoint("http://receiver.example/events", production=True)
    # Loopback and private/link-local addresses are refused.
    with pytest.raises(ValueError):
        assert_safe_endpoint("https://127.0.0.1/events", production=True)
    with pytest.raises(ValueError):
        assert_safe_endpoint("https://169.254.169.254/latest", production=True)
    with pytest.raises(ValueError):
        assert_safe_endpoint("https://10.0.0.5/events", production=True)
    # A non-standard production port is refused.
    with pytest.raises(ValueError):
        assert_safe_endpoint("https://receiver.example:8443/events", production=True)
    # A well-formed public https endpoint on 443 is allowed.
    assert_safe_endpoint("https://receiver.example/events", production=True)
    # Loopback allowed only in explicit local mode.
    assert_safe_endpoint("http://127.0.0.1/events", production=False, allow_loopback=True)


def test_stream_intersection_and_lifecycle() -> None:
    result = streams.create_stream(
        stream_id="s-1", receiver_reference="fixture-enterprise",
        requested_event_types=("evidence-freshness-change", "session-revoked", "made-up"),
        transmitter_supported=_SUPPORTED)
    assert result.ok and result.stream is not None
    # Only the mutually supported, known event survives.
    assert result.stream.event_types == ("evidence-freshness-change",)
    assert result.stream.supports("evidence-freshness-change")
    assert not result.stream.supports("session-revoked")

    # No mutual events -> refused.
    empty = streams.create_stream(
        stream_id="s-2", receiver_reference="e", requested_event_types=("session-revoked",),
        transmitter_supported=_SUPPORTED)
    assert not empty.ok

    # Pause disables delivery; resume re-enables.
    paused = streams.pause(result.stream).stream
    assert paused is not None and not paused.supports("evidence-freshness-change")
    resumed = streams.resume(paused).stream
    assert resumed is not None and resumed.supports("evidence-freshness-change")


def test_stream_subjects_and_verify() -> None:
    stream = streams.create_stream(
        stream_id="s-1", receiver_reference="e",
        requested_event_types=("passport-revoked",), transmitter_supported=_SUPPORTED).stream
    assert stream is not None
    # Empty subject set means "all entitled subjects".
    assert stream.has_subject("sha256:anyone")
    scoped = streams.add_subject(stream, "sha256:agent")
    assert scoped.has_subject("sha256:agent")
    assert not scoped.has_subject("sha256:other")
    without = streams.remove_subject(scoped, "sha256:agent")
    assert without.subjects == ()
    # Verify detects a tampered stream hash.
    ok, _ = streams.verify_stream(stream.to_public_dict())
    assert ok
    tampered = dict(stream.to_public_dict())
    tampered["event_types"] = ["session-revoked"]
    assert not streams.verify_stream(tampered)[0]
