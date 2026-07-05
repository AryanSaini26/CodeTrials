# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 12: DLP labels and redaction."""

from __future__ import annotations

from codetrials.gateway.common import find_forbidden_keys
from codetrials.gateway.dlp import label_payload, redact_payload

_PAYLOAD = {"fields": [
    {"key": "api_key", "value_sample": "sk-EXAMPLEfake1234567890"},
    {"key": "customer_email", "value_sample": "person@example.com"},
    {"key": "note", "value_sample": "update the docs"}]}


def test_labels_and_no_raw_values() -> None:
    result = label_payload(_PAYLOAD)
    labels = {f.label for f in result.field_labels}
    assert "secret_like" in labels
    assert "customer_sensitive" in labels
    assert find_forbidden_keys(result.to_dict()) == []
    # Redacted output carries no raw values.
    redacted = redact_payload(_PAYLOAD)
    assert "sk-EXAMPLE" not in str(redacted)
